/*
 * VEXAR S-43 car firmware: drive + FPV + Gate-0 latency test
 * Board: Seeed XIAO ESP32S3 Sense (SKU 113991115)
 *
 * Arduino IDE: board "XIAO_ESP32S3", Tools > PSRAM: "OPI PSRAM".
 * Works with esp32 Arduino core 2.0.x and 3.x.
 *
 * Latency rule (VEXAR): every choice here is made for the lowest and steadiest
 * end-to-end delay:
 *   - Wi-Fi power save OFF (power save adds 100+ ms spikes).
 *   - Control and video use separate servers/sockets (video never queues the wheel).
 *   - Control is applied the moment a packet arrives, in the receive handler.
 *   - Camera grabs the LATEST frame and drops old ones; small frames (QVGA) by default.
 *   - Failsafe: no command for FAILSAFE_MS -> motor off, wheels straight.
 *   - Speed control (v0.4, steering expo and angle cap v0.5) runs on the car, inside the same receive handler: it adds
 *     no transport delay. See SPEED.md for the physics behind the numbers below.
 *   - v0.7 (LATENCY.md): TCP_NODELAY on every socket (Nagle + the phone's delayed ACK could hold the last
 *     piece of a frame), video task on core 1 (core 0 is the radio's), telemetry sent from the server's own
 *     task, flash writes only while the car is stopped, AP at 20 MHz (HT20), night mode off so the camera
 *     never stretches a frame, and the car measures its own frame age (capture -> sent).
 *     Lift-off limit (MU_EST): the self-locking worm would lock the rear wheels on a hard lift in a corner.
 *   - v0.8 (hangar/HANGAR.md): UDP link for the hangar gateway. A phone on the car's own AP keeps the
 *     WebSockets (a browser cannot do raw UDP). In the hangar the gateway talks UDP on port UDP_PORT:
 *     the same control packets, telemetry as JSON datagrams, and each JPEG cut into numbered fragments
 *     (VID_CHUNK bytes). A lost fragment loses only its own frame: nothing is resent and the next frame is
 *     never held behind it (TCP over Wi-Fi holds every byte behind a lost segment until it is resent).
 *     Drive packets older than the last one applied (by seq) are dropped: UDP may reorder them.
 *     Only a gateway that said HELLO with this car's HANGAR_KEY is obeyed.
 *   - v0.9 (LATENCY_PLAN.md steps 2 and 3): the camera runs faster and the frame leaves while it is still read out.
 *     Camera speed levels: 0 stock, 1 XCLK 24 MHz, 2 = 1 + the sensor's own clock boost (OV2640 / OV3660 /
 *     OV5640: the XIAO Sense has shipped all three). At boot the car measures every level for 1.5 s and keeps
 *     the fastest one that delivers clean frames; it drops to level 0 by itself if the camera stalls.
 *     Streaming (UDP only): a patched copy of the camera driver (src/cam/cam_hal.c) announces each 1 KB the
 *     DMA brings in; full 1400-byte fragments go out at once and the last one at the JPEG end marker, without
 *     waiting for the frame's VSYNC. Fragments carry count 0 until the last one, which carries the real count.
 *   - v0.10 (LATENCY_PLAN.md, "2026-12-25"): a phone connected straight to the car also gets the frame while the sensor
 *     reads it out (one WebSocket message in pieces); video sockets use the Wi-Fi video queue; the radio never falls
 *     back to the 1-11 Mbps 802.11b rates (one frame at 1 Mbps is ~75 ms of airtime); optional fixed exposure.
 *   - v0.12 (hangar/TIMING.md): lap timing. A receiver looks up at the light line over the start. An interrupt stores the
 *     time of the crossing and nothing else; loop() sends it to the gateway until the gateway confirms it. Nothing in the
 *     drive or video path waits for it. Packet 0x21 lets the gateway read this car's clock.
 *   - v0.13 (tools/feel_sim.mjs): letting go rolls out, the brake half of the joystick brakes progressively inside the
 *     rear tyres' grip, and the phone page has new stick curves. The command still leaves with the touch event.
 *   - v0.14 (app_ui/app/touch.js): phone page only. The thumbs feel the weight of the steering, the brake, the tyres at
 *     their limit and a lost link, worked out from the command and the speed after the command has left.
 *
 * Wiring (XIAO pin -> part):
 *   D0  (GPIO1) -> front lights (6 white LEDs in parallel, one 47R for all)
 *   D1  (GPIO2) -> steering servo signal
 *   D2  (GPIO3) -> DRV8833 AIN1
 *   D3  (GPIO4) -> DRV8833 AIN2      (AOUT1/AOUT2 -> 8520 motor)
 *   D4  (GPIO5) -> rear lights (6 red LEDs in parallel, one 100R for all)
 *   D5  (GPIO6) -> battery sense: BAT+ -100k- D5 -100k- GND (optional)
 *   D8  (GPIO7) -> timing sensor OUT (TSSP77038, VS -> 3V3, GND -> GND). Leave the SD slot empty: it shares this pin
 *   BAT+/BAT- pads on the back -> 1S LiPo. DRV8833 VM and servo + -> BAT+ too.
 *   All grounds common.
 */
#include <Arduino.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <esp_camera.h>
#include <esp_http_server.h>
#include <Preferences.h>
#include <esp_timer.h>
#include <driver/gpio.h>
#include <lwip/sockets.h>
#include "web.h"

// ------------------------------------------------------------------ config
#define FW_VERSION    "0.14"
#define CAR_ID        "001"
#define AP_SSID       "VEXAR-" CAR_ID
#define AP_PASS       "vexar2026"        // 8+ chars; change per car
#define AP_CHANNEL    6                   // keep 6 for iPhones: their AirDrop radio visits channel 6 anyway, from others it hops away
#define NO_11B_RATES  1                   // v0.10: slowest rate 6 Mbps instead of 1. Set 0 if a phone or router will not connect
// Leave STA_SSID empty to run as its own access point (lowest latency for Gate 0).
#define STA_SSID      ""
#define STA_PASS      ""

#define FAILSAFE_MS   250                 // no command for this long -> stop

// hangar UDP link (v0.8)
#define UDP_PORT      4210
#define HANGAR_KEY    0x56583433UL        // per car; the gateway's config holds the same value. Change per car
#define PEER_TIMEOUT_MS 2000              // gateway silent this long -> stop sending it video / telemetry
#define VID_CHUNK     1400                // JPEG bytes per datagram (+8 header): under the 1500 MTU, no IP fragmentation

// camera speed (v0.9)
#define XCLK_STOCK_HZ 20000000
#define XCLK_FAST_HZ  24000000              // OV2640 / OV3660 / OV5640 all take 6-27 MHz in
#define CAM_LEVEL_TOP 2
#define TUNE_MS       1500                  // measuring time per level at boot
#define THROTTLE_MAX  100                 // hard ceiling in %; the speed class (below) is the real cap
#define SERVO_CENTER_US 1500
#define SERVO_RANGE_US  450               // +/- from centre at full lock
#define SERVO_TRIM_US   0                 // fine centre trim
#define SERVO_REVERSE   false
#define MOTOR_REVERSE   false

// ------------------------------------------------------------------ speed control (v0.4 / v0.5)
// Classes are set by race control only (packet 0x04 + PIN), never from the driver's screen.
// cap: top speed in mm/s (0 = no cap). aSafe: lateral limit for the steering assist in
// hundredths of g (0 = off). slew: throttle rise limit above 60 % in %/s (0 = off).
// expo: steering curve in hundredths, out = (1-e)x + e x^3: softer round centre, full lock kept.
// v0.5 (firmware/tools/drive_sim.py): expo and the ROOKIE cap 0.75 cut offs per lap for new
// drivers from ~10 to ~1.3, and the assist now caps the angle instead of scaling every input.
// Rollover of the S-43 with the V2 GT-R shell starts near 1.25 g (CG 11.6 mm), so aSafe stays below 1 g.
struct SpeedClass { const char *name; uint16_t cap; uint16_t aSafe; uint16_t slew; uint8_t expo; };
static const SpeedClass CLASSES[] = {
  {"ROOKIE",  750, 75, 250, 70},     // 0.75 m/s = 116 km/h scale
  {"PRO",    1250, 85,   0, 50},     // 1.25 m/s = 194 km/h scale
  {"RACE",   1500, 95,   0, 50},     // 1.50 m/s = 232 km/h scale
  {"OPEN",      0,  0,   0,  0},     // bench and calibration only
};
#define N_CLASSES       (sizeof(CLASSES) / sizeof(CLASSES[0]))
#define DEFAULT_CLASS   0                 // a new car boots as ROOKIE
#define RC_PIN          4343              // race-control PIN; change per car / event
#define CAL_DEFAULT     448               // mm/s of top speed per volt across the motor, 16 mm tyres (420 with 15); measure per car
#define REVERSE_SHARE   0.6f              // reverse cap as a share of the forward cap
#define VBAT_ASSUME     4.2f              // no divider fitted: assume a full cell (never exceeds the cap)
#define WB_M            0.0615f           // wheelbase (nominal)
#define LOCK_DEG        25.0f             // steering angle at 100 %
#define VEST_TAU_UP     0.30f             // s, speed model rise (measure: 0 -> 63 % of top speed)
#define VEST_TAU_DN     0.15f             // s, speed model fall / brake
// v0.7 lift-off limit. The stock single-start worm (lead 5.7 deg, brass on POM, friction angle ~9 deg) is
// self-locking: the wheels cannot back-drive the motor, so on lift-off the rear wheels slow as fast as the motor.
// Asking for more than the rear tyres can give locks them, and a locked rear tyre has no side grip left (spin).
// The firmware keeps the requested deceleration inside the rear axle's friction circle (tools/drive_sim.py:
// RACE rear-lock spins 0.07-0.10 per lap -> 0, lap times unchanged). Classes with an assist only; OPEN is raw.
#define MU_EST           0.9f              // tyre mu assumed (SPEED.md: hard TPU, mu <= 0.9)
#define REAR_BRAKE_SHARE 0.44f             // 0.6 rear load / (1 + mu*h/L = 1.17) * 0.85 margin
// v0.13 (tools/feel_sim.mjs brake): letting go of the throttle rolls out at COAST_MS2, and the brake half of the
// joystick goes from there up to all the rear tyres can give. Before, letting go braked fully and pulling the
// stick back asked for more than the tyres have. Reverse starts only after the car has stopped. Failsafe is not touched.
#define COAST_MS2        2.0f
#define STOPPED_MMS      60.0f
// RACE may corner at 0.95 g, above MU_EST: the circle then left nothing for braking, and with the wheels held at full lock the
// car did not slow at all (since v0.7, found by tools/test_brake.py). It always slows at least this much.
#define BRAKE_FLOOR_MS2  1.0f

// ------------------------------------------------------------------ pins
#define PIN_LIGHT_F   1
#define PIN_SERVO     2
#define PIN_MOTOR_A   3
#define PIN_MOTOR_B   4
#define PIN_LIGHT_R   5
#define PIN_BATT      6
static const int PIN_TIMING  = 7;    // D8: timing sensor output, low while the 38 kHz light is seen (v0.12). Shared with the SD slot: no SD card

// LEDC channels: camera XCLK owns channel 0 / timer 0, so start at 2.
// Channel n uses timer (n/2)%4 -> motor 2,3 (20 kHz), servo 4 (50 Hz), lights 6,7 (5 kHz)
#define CH_MOTOR_A 2
#define CH_MOTOR_B 3
#define CH_SERVO   4
#define CH_LIGHT_F 6
#define CH_LIGHT_R 7
#define MOTOR_HZ 20000
#define MOTOR_BITS 10
#define SERVO_HZ 50
#define SERVO_BITS 14
#define LIGHT_HZ 5000
#define LIGHT_BITS 8

// XIAO ESP32S3 Sense camera pins (Espressif CameraWebServer, CAMERA_MODEL_XIAO_ESP32S3)
#define CAM_PIN_XCLK 10
#define CAM_PIN_SIOD 40
#define CAM_PIN_SIOC 39
#define CAM_PIN_D7 48
#define CAM_PIN_D6 11
#define CAM_PIN_D5 12
#define CAM_PIN_D4 14
#define CAM_PIN_D3 16
#define CAM_PIN_D2 18
#define CAM_PIN_D1 17
#define CAM_PIN_D0 15
#define CAM_PIN_VSYNC 38
#define CAM_PIN_HREF 47
#define CAM_PIN_PCLK 13

// ------------------------------------------------------------------ PWM (core 2.x / 3.x)
static void pwmInit(uint8_t pin, uint8_t ch, uint32_t hz, uint8_t bits) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  ledcAttachChannel(pin, hz, bits, ch);
#else
  ledcSetup(ch, hz, bits);
  ledcAttachPin(pin, ch);
#endif
}
static void pwmWrite(uint8_t pin, uint8_t ch, uint32_t duty) {
#if ESP_ARDUINO_VERSION_MAJOR >= 3
  (void)ch;
  ledcWrite(pin, duty);
#else
  (void)pin;
  ledcWrite(ch, duty);
#endif
}

// ------------------------------------------------------------------ state
static volatile uint32_t lastCmdMs = 0;
static volatile int8_t cmdSteer = 0, cmdThrottle = 0;
static volatile bool lightsOn = false;
static volatile bool failsafe = true;
static volatile uint32_t brakeUntilMs = 0;
static int8_t prevThrottle = 0;

// speed control state (written by the control handler and by loop(): guarded by driveMux)
static portMUX_TYPE driveMux = portMUX_INITIALIZER_UNLOCKED;
static volatile uint8_t speedClass = DEFAULT_CLASS;
static volatile uint16_t calMmsPerV = CAL_DEFAULT;
static volatile float vbat = VBAT_ASSUME;      // filtered battery volts used for the cap
static volatile bool vbatMeasured = false;
static float vEst = 0;                          // model speed, mm/s, signed
static float thrOut = 0;                        // throttle after the slew limit, %
static uint32_t driveMs = 0;
static float steerOutFrac = 0;                  // last steering output, share of full lock (for the lift-off limit)
static volatile int steerPct = 100;             // steering available after the assist, % (telemetry)
static volatile bool nvsDirty = false;
static volatile uint8_t rcBad = 0;
static volatile uint32_t rcLockUntil = 0;
static Preferences prefs;

static httpd_handle_t ctlServer = nullptr, vidServer = nullptr;
static volatile int ctlFd = -1, vidFd = -1;
static volatile uint32_t framesSent = 0, lastFrameBytes = 0;
static volatile uint32_t camErrors = 0, sendErrors = 0, camResets = 0;
static volatile uint32_t ageSumUs = 0, ageN = 0, ageMaxUs = 0;   // capture -> sent, per telemetry window
static camera_config_t camCfg;
static volatile framesize_t wantSize = FRAMESIZE_QVGA;
// hangar UDP link (v0.8)
static int udpSock = -1;
static struct sockaddr_in udpPeer;
static portMUX_TYPE udpMux = portMUX_INITIALIZER_UNLOCKED;   // udpPeer is written by udpTask, read by video and loop
static struct sockaddr_in peerCopy() { taskENTER_CRITICAL(&udpMux); struct sockaddr_in p = udpPeer; taskEXIT_CRITICAL(&udpMux); return p; }
static volatile bool udpHasPeer = false;
static volatile uint32_t udpSeenMs = 0;
static volatile uint16_t lastSeq = 0;
static volatile bool haveSeq = false;
static volatile uint32_t udpStale = 0, udpFragFail = 0;
static bool udpPeerLive() { return udpHasPeer && millis() - udpSeenMs < PEER_TIMEOUT_MS; }
static volatile int wantQuality = 14;
// v0.9 camera speed and streaming
extern "C" void (*vexar_cam_hook)(const camera_fb_t *fb, int what);   // src/cam/cam_hal.c
static volatile uint8_t camLevel = 0, wantLevel = 255;   // 255: automatic (the boot measurement decides)
static volatile uint8_t bestLevel = 0;
static float tuneFps[CAM_LEVEL_TOP + 1] = {0};
static volatile uint32_t sensorFrames = 0, camBad = 0;   // frames the sensor finished / abandoned (all, sent or not)
static volatile bool wantStream = true;
static volatile uint8_t wantExpMs = 0;                   // v0.10: fixed exposure in ms, 0 = automatic. QVGA only
static uint16_t sensorPid = 0;
static TaskHandle_t videoTaskH = nullptr;
static portMUX_TYPE camMux = portMUX_INITIALIZER_UNLOCKED;
static struct { const camera_fb_t *fb; size_t len; uint32_t seq; int what; } camLive = {nullptr, 0, 0, 3};

// ------------------------------------------------------------------ actuators
static void setSteer(int8_t s) {               // -100..100, + = right
  if (SERVO_REVERSE) s = -s;
  int us = SERVO_CENTER_US + SERVO_TRIM_US + (int)s * SERVO_RANGE_US / 100;
  uint32_t duty = (uint32_t)((uint64_t)us * ((1u << SERVO_BITS) - 1) * SERVO_HZ / 1000000ULL);
  pwmWrite(PIN_SERVO, CH_SERVO, duty);
}

static void setMotor(float d) {                 // -1..1 of full duty, + = forward
  if (MOTOR_REVERSE) d = -d;
  d = constrain(d, -1.0f, 1.0f);
  uint32_t full = (1u << MOTOR_BITS) - 1;
  uint32_t duty = (uint32_t)(fabsf(d) * full + 0.5f);
  if (duty > 0 && d > 0) {        // DRV8833: IN1 PWM, IN2 low = forward, fast decay
    pwmWrite(PIN_MOTOR_A, CH_MOTOR_A, duty);
    pwmWrite(PIN_MOTOR_B, CH_MOTOR_B, 0);
  } else if (duty > 0) {
    pwmWrite(PIN_MOTOR_A, CH_MOTOR_A, 0);
    pwmWrite(PIN_MOTOR_B, CH_MOTOR_B, duty);
  } else {            // both high = brake
    pwmWrite(PIN_MOTOR_A, CH_MOTOR_A, full);
    pwmWrite(PIN_MOTOR_B, CH_MOTOR_B, full);
  }
}

// Highest duty (0..1) at full throttle for the current class: the class cap turned into a
// motor voltage and divided by the battery voltage, so a full and a tired cell give the
// same top speed. The motor never goes faster than the cap; under load it is a bit slower.
static float dutyLimit() {
  float lim = THROTTLE_MAX / 100.0f;
  const SpeedClass &c = CLASSES[speedClass];
  if (c.cap) lim = fminf(lim, (c.cap / (float)calMmsPerV) / fmaxf(vbat, 2.8f));
  return lim;
}

// Steering available at the model speed: keeps v^2 * tan(delta) / WB under aSafe. It is a
// ceiling on the angle (v0.5); v0.4 scaled every input by it, which changed the steering
// gain with speed and made drivers weave (drive_sim: 4.2 -> 0.2 offs per lap for a pro in PRO).
static float steerLimit(float vMms) {
  const SpeedClass &c = CLASSES[speedClass];
  float v = fabsf(vMms) / 1000.0f;
  if (!c.aSafe || v < 0.3f) return 1.0f;
  float dMax = atanf(c.aSafe * 0.0981f * WB_M / (v * v)) * 57.2958f;
  return fminf(1.0f, dMax / LOCK_DEG);
}

// Turns the driver's command into outputs. Called at once by the control handler (no
// added delay) and every 5 ms by loop() so the model, the slew and the assist keep up.
static void driveUpdate(uint32_t now) {
  float duty, steerFrac;
  int8_t s;
  taskENTER_CRITICAL(&driveMux);
  float dt = driveMs ? (now - driveMs) / 1000.0f : 0;
  if (dt > 0.1f) dt = 0.1f;
  driveMs = now;
  const SpeedClass &c = CLASSES[speedClass];
  float want = failsafe ? 0 : (float)cmdThrottle;
  if (c.slew && want > 60 && want > thrOut) thrOut = fminf(want, fmaxf(thrOut, 60.0f) + c.slew * dt);
  else thrOut = want;
  float lim = dutyLimit();
  duty = thrOut / 100.0f * lim * (thrOut < 0 ? REVERSE_SHARE : 1.0f);
  float target = duty * vbat * calMmsPerV;                   // steady speed this duty gives, mm/s
  if (c.aSafe && !failsafe && vEst > STOPPED_MMS && target < vEst) {   // lift-off / brake: stay inside the rear friction circle
    float v = vEst / 1000.0f;
    float aLat = v * v * tanf(fabsf(steerOutFrac) * LOCK_DEG * 0.0174533f) / WB_M;
    float muG = MU_EST * 9.81f;
    float aMax = fmaxf(BRAKE_FLOOR_MS2, REAR_BRAKE_SHARE * sqrtf(fmaxf(0.0f, muG * muG - aLat * aLat)));
    float coast = fminf(COAST_MS2, aMax), pull = fmaxf(0.0f, -thrOut / 100.0f);
    target = fmaxf(fmaxf(0.0f, target), vEst - (coast + pull * (aMax - coast)) * 1000.0f * VEST_TAU_DN);
    duty = target / (vbat * calMmsPerV);
  }
  float tau = (fabsf(target) > fabsf(vEst) && target * vEst >= 0) ? VEST_TAU_UP : VEST_TAU_DN;
  if (dt > 0) vEst += (target - vEst) * fminf(1.0f, dt / tau);
  steerFrac = steerLimit(vEst);
  s = failsafe ? 0 : cmdSteer;
  float e = c.expo / 100.0f;
  taskEXIT_CRITICAL(&driveMux);
  steerPct = (int)(steerFrac * 100);
  float x = s / 100.0f;
  x = (1.0f - e) * x + e * x * x * x;                         // expo
  x = fmaxf(-steerFrac, fminf(steerFrac, x));                  // assist: cap the angle, 1:1 below it
  steerOutFrac = x;
  setSteer((int8_t)lroundf(x * 100.0f));
  setMotor(duty);
}

static void updateLights(uint32_t now) {
  bool braking = now < brakeUntilMs || failsafe;
  pwmWrite(PIN_LIGHT_F, CH_LIGHT_F, lightsOn ? 255 : 0);
  uint32_t rear = braking ? 255 : (lightsOn ? 50 : 0);     // tail 20 %, brake 100 %
  pwmWrite(PIN_LIGHT_R, CH_LIGHT_R, rear);
}

static void applyCommand(int8_t steer, int8_t throttle, bool lights) {
  uint32_t now = millis();
  if (prevThrottle > 5 && throttle <= 0) brakeUntilMs = now + 600;
  prevThrottle = throttle;
  cmdSteer = steer;
  cmdThrottle = throttle;
  lightsOn = lights;
  lastCmdMs = now;
  failsafe = false;
  driveUpdate(now);
  updateLights(now);
}

static void enterFailsafe() {
  failsafe = true;
  cmdThrottle = 0;
  cmdSteer = 0;
  driveUpdate(millis());
  updateLights(millis());
}

// ------------------------------------------------------------------ camera
static void camHook(const camera_fb_t *fb, int what);
static bool cameraInit() {
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0;
  c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0 = CAM_PIN_D0; c.pin_d1 = CAM_PIN_D1; c.pin_d2 = CAM_PIN_D2; c.pin_d3 = CAM_PIN_D3;
  c.pin_d4 = CAM_PIN_D4; c.pin_d5 = CAM_PIN_D5; c.pin_d6 = CAM_PIN_D6; c.pin_d7 = CAM_PIN_D7;
  c.pin_xclk = CAM_PIN_XCLK; c.pin_pclk = CAM_PIN_PCLK; c.pin_vsync = CAM_PIN_VSYNC; c.pin_href = CAM_PIN_HREF;
  c.pin_sccb_sda = CAM_PIN_SIOD; c.pin_sccb_scl = CAM_PIN_SIOC;
  c.pin_pwdn = -1; c.pin_reset = -1;
  c.xclk_freq_hz = XCLK_STOCK_HZ;              // never 16 MHz: that switches the driver to DMA-into-PSRAM, which has no chunk hook
  c.pixel_format = PIXFORMAT_JPEG;
  c.frame_size = FRAMESIZE_QVGA;
  c.jpeg_quality = wantQuality;
  c.fb_count = 2;
  c.fb_location = CAMERA_FB_IN_PSRAM;
  c.grab_mode = CAMERA_GRAB_LATEST;          // never send a stale frame
  if (!psramFound()) { c.fb_location = CAMERA_FB_IN_DRAM; c.fb_count = 1; }
  camCfg = c;
  esp_err_t err = esp_camera_init(&c);
  if (err != ESP_OK) { Serial.printf("camera init failed 0x%x\n", err); return false; }
  sensor_t *s = esp_camera_sensor_get();
  if (s) {
    s->set_vflip(s, 0); s->set_hmirror(s, 0);
    s->set_aec2(s, 0);      // night mode off: in low light the sensor would otherwise lengthen frames (fps and delay)
    sensorPid = s->id.PID;
  }
  vexar_cam_hook = camHook;
  return true;
}

static const char *sensorName() {
  switch (sensorPid) {
    case OV2640_PID: return "OV2640";
    case OV3660_PID: return "OV3660";
    case OV5640_PID: return "OV5640";
    default: return "?";
  }
}

// Camera speed level. set_framesize() rewrites the sensor's clocks, so the boost is applied after it, every time.
//   OV2640: CLKRC bit 7, the internal clock doubler (datasheet: CIF up to 60 fps; QVGA is read in CIF mode).
//   OV3660: PLL pre-divider /2 instead of /3 (driver stock: SYSCLK 50 MHz, PCLK 10 MHz -> x1.5).
//   OV5640: PLL multiplier 250 instead of 180 (x1.39). PCLK stays far below what the S3 camera port takes.
static void applyCamLevel(sensor_t *s, uint8_t lvl, framesize_t fs) {
  if (lvl > CAM_LEVEL_TOP) lvl = CAM_LEVEL_TOP;
  s->set_xclk(s, LEDC_TIMER_0, (lvl >= 1 ? XCLK_FAST_HZ : XCLK_STOCK_HZ) / 1000000);
  s->set_framesize(s, fs);
  if (lvl >= 2) {
    switch (sensorPid) {
      case OV2640_PID: s->set_reg(s, 0x111, 0x80, 0x80); break;     // bank 1 (sensor), reg 0x11 CLKRC
      case OV3660_PID: s->set_pll(s, 0, 30, 1, 0, 2, 0, 1, 10); break;
      case OV5640_PID: s->set_pll(s, 0, 250, 4, 0, 2, 2, 1, 4); break;
      default: break;                                              // unknown sensor: XCLK only
    }
  }
  camLevel = lvl;
}

// Fixed exposure (v0.10). Automatic exposure in a dim room uses the whole frame time, and half of the exposure is delay.
// Here the shutter is fixed and only the gain adapts (more noise in the dark). Use 10 ms under 50 Hz mains lamps (their
// light repeats every 10 ms), less only under flicker-free light. Called after every applyCamLevel().
static void applyExposure(sensor_t *s, uint8_t ms, framesize_t fs) {
  if (!ms || fs != FRAMESIZE_QVGA) { s->set_exposure_ctrl(s, 1); return; }
  int rows = 336;                                                  // OV2640, CIF mode: lines per frame with blanking
  if (sensorPid != OV2640_PID) rows = (s->get_reg(s, 0x380e, 0xff) << 8) | s->get_reg(s, 0x380f, 0xff);
  float fps = tuneFps[camLevel] > 1 ? tuneFps[camLevel] : 25;
  int lines = constrain((int)(ms * fps * rows / 1000.0f + 0.5f), 4, rows - 8);
  s->set_exposure_ctrl(s, 0);
  if (sensorPid == OV2640_PID) s->set_gainceiling(s, GAINCEILING_16X);
  s->set_aec_value(s, lines);
}

// Called by the camera driver task for every 1 KB of a frame (see src/cam/cam_hal.c). Short on purpose.
static void camHook(const camera_fb_t *fb, int what) {
  portENTER_CRITICAL(&camMux);
  if (what == 0) camLive.seq++;
  camLive.fb = fb; camLive.len = fb->len; camLive.what = what;
  portEXIT_CRITICAL(&camMux);
  if (what == 2) sensorFrames++;
  else if (what == 3) camBad++;
  if (videoTaskH) xTaskNotifyGive(videoTaskH);
}

// v0.8: one JPEG as numbered datagrams to the gateway. Header (8 bytes):
//   0x30, frameId lo, frameId hi, fragment index, fragment count, age lo, age hi (ms, capture -> send), 0
// No resend. If the radio has no buffer for a fragment (ENOMEM/EAGAIN) the rest of the frame is abandoned:
// a frame missing a fragment is useless, and the next, newer frame should get the airtime.
// v0.9: a streamed frame sends count 0 until its last fragment, which carries the real count.
static uint16_t vidFrameId = 0;
static esp_err_t sendFragUdp(uint16_t fid, uint8_t idx, uint8_t n, const uint8_t *data, size_t k, uint32_t ageMs) {
  static uint8_t pkt[8 + VID_CHUNK];
  if (ageMs > 65535) ageMs = 65535;
  struct sockaddr_in to = peerCopy();
  pkt[0] = 0x30; pkt[1] = fid & 255; pkt[2] = fid >> 8; pkt[3] = idx; pkt[4] = n;
  pkt[5] = ageMs & 255; pkt[6] = ageMs >> 8; pkt[7] = 0;
  memcpy(pkt + 8, data, k);
  int r = -1;
  for (int tries = 0; tries < 3; tries++) {          // a full TX queue empties in ~1 ms at HT20
    r = sendto(udpSock, pkt, 8 + k, 0, (struct sockaddr *)&to, sizeof(to));
    if (r >= 0 || (errno != ENOMEM && errno != EAGAIN)) break;
    vTaskDelay(1);
  }
  if (r < 0) { udpFragFail++; return ESP_FAIL; }
  return ESP_OK;
}

static esp_err_t sendFrameUdp(const uint8_t *buf, size_t len, uint32_t ageMs) {
  size_t n = (len + VID_CHUNK - 1) / VID_CHUNK;
  if (n == 0 || n > 255) return ESP_FAIL;
  uint16_t fid = ++vidFrameId;
  for (size_t i = 0; i < n; i++) {
    size_t off = i * VID_CHUNK, k = len - off < VID_CHUNK ? len - off : VID_CHUNK;
    if (sendFragUdp(fid, i, n, buf + off, k, ageMs) != ESP_OK) return ESP_FAIL;
  }
  return ESP_OK;
}

static void noteAge(int64_t age) {
  if (age > 0 && age < 2000000) {
    ageSumUs += (uint32_t)age; ageN++;
    if ((uint32_t)age > ageMaxUs) ageMaxUs = (uint32_t)age;
  }
}

// v0.10: one piece of a WebSocket message, header and data in one TCP segment. A frame is one binary message: the first
// piece carries the opcode, the others are continuations, the last one has FIN. The browser delivers it when FIN arrives.
static esp_err_t sendPieceWs(int fd, uint8_t idx, bool last, const uint8_t *data, size_t k) {
  static uint8_t pkt[4 + VID_CHUNK];
  size_t h = k < 126 ? 2 : 4;
  pkt[0] = (last ? 0x80 : 0) | (idx == 0 ? 0x02 : 0x00);
  if (h == 2) pkt[1] = k; else { pkt[1] = 126; pkt[2] = k >> 8; pkt[3] = k & 255; }
  if (k) memcpy(pkt + h, data, k);
  for (size_t off = 0; off < h + k;) {
    int r = send(fd, pkt + off, h + k - off, 0);
    if (r <= 0) return ESP_FAIL;
    off += r;
  }
  return ESP_OK;
}

// One pass of the streaming sender: send what the driver has announced since the last pass. ws < 0: UDP to the gateway,
// else the phone's video socket. The frame buffer stays the driver's: it is recycled only after the next frame has
// finished (fb_count 2, GRAB_LATEST), so a frame two behind the sensor is given up. Returns an error if the socket failed.
static esp_err_t streamStep(int ws) {
  static uint32_t seq = 0;
  static const uint8_t *buf = nullptr;
  static size_t sent = 0, scanned = 0;
  static uint8_t idx = 0;
  static bool done = true;
  static uint16_t fid = 0;
  static int64_t cap = 0;
  static int sink = -1;
  // an abandoned WebSocket message still has to be closed: the page drops it (no JPEG end marker)
  auto drop = [&]() -> esp_err_t { done = true; return (sink >= 0 && idx > 0) ? sendPieceWs(sink, idx, true, nullptr, 0) : ESP_OK; };
  portENTER_CRITICAL(&camMux);
  const camera_fb_t *fb = camLive.fb; size_t len = camLive.len; uint32_t sq = camLive.seq; int what = camLive.what;
  portEXIT_CRITICAL(&camMux);
  if (!fb) return ESP_OK;
  if (ws != sink && !done) done = true;              // the viewer changed in the middle of a frame: start with the next one
  if (sq != seq) {                                   // a new frame began (any unfinished one is dropped: newest wins)
    if (!done && drop() != ESP_OK) return ESP_FAIL;
    seq = sq; buf = fb->buf; sent = scanned = 0; idx = 0; done = false; fid = ++vidFrameId; sink = ws;
    cap = (int64_t)fb->timestamp.tv_sec * 1000000LL + fb->timestamp.tv_usec;
  }
  if (done || fb->buf != buf) return ESP_OK;
  if (what == 3) return drop();
  size_t end = len; bool fin = false;
  // the end marker FF D9 cannot occur inside JPEG data (a data byte 0xFF is always followed by 0x00)
  for (size_t i = scanned ? scanned - 1 : 0; i + 1 < len; i++) {
    if (buf[i] == 0xFF && buf[i + 1] == 0xD9) { end = i + 2; fin = true; break; }
  }
  scanned = len;
  if (what == 2 && !fin) return drop();              // finished without an end marker: a broken frame
  while (end - sent >= VID_CHUNK || (fin && end > sent)) {
    size_t k = end - sent < VID_CHUNK ? end - sent : VID_CHUNK;
    bool last = fin && sent + k == end;
    if (idx == 255 && !last) return drop();
    if (camLive.seq - seq >= 2) return drop();       // a slow socket: this buffer is being written again
    uint32_t ageMs = (uint32_t)((esp_timer_get_time() - cap) / 1000);
    esp_err_t err = ws >= 0 ? sendPieceWs(ws, idx, last, buf + sent, k) : sendFragUdp(fid, idx, last ? idx + 1 : 0, buf + sent, k, ageMs);
    if (err != ESP_OK) { sendErrors++; done = true; return ws >= 0 ? ESP_FAIL : ESP_OK; }
    idx++; sent += k;
  }
  if (fin) {
    done = true; framesSent++; lastFrameBytes = end;
    noteAge(esp_timer_get_time() - cap);
  }
  return ESP_OK;
}

// Boot measurement: sensor frames per second at every speed level, then keep the fastest clean one.
// A level must beat the one below it by 5 % and lose under 5 % of its frames; otherwise it buys nothing.
static void tuneCamera() {
  sensor_t *s = esp_camera_sensor_get();
  if (!s) return;
  uint8_t best = 0;
  for (uint8_t l = 0; l <= CAM_LEVEL_TOP; l++) {
    applyCamLevel(s, l, (framesize_t)wantSize);
    vTaskDelay(pdMS_TO_TICKS(300));                  // let exposure and the PLL settle
    uint32_t f0 = sensorFrames, b0 = camBad;
    vTaskDelay(pdMS_TO_TICKS(TUNE_MS));
    uint32_t good = sensorFrames - f0, bad = camBad - b0;
    tuneFps[l] = good * 1000.0f / TUNE_MS;
    if (good > 0 && bad * 20 < good + bad && tuneFps[l] > tuneFps[best] * 1.05f) best = l;
  }
  bestLevel = best;
  applyCamLevel(s, wantLevel <= CAM_LEVEL_TOP ? wantLevel : best, (framesize_t)wantSize);
  Serial.printf("camera %s: fps by level %.1f / %.1f / %.1f -> level %u\n", sensorName(), tuneFps[0], tuneFps[1], tuneFps[2], camLevel);
}

// video task: push the newest JPEG to the one viewer (the gateway over UDP, or a phone over WebSocket)
static void restartCamera(framesize_t fs, int q) {
  camResets++;
  esp_camera_deinit();
  vTaskDelay(pdMS_TO_TICKS(100));
  camera_config_t c = camCfg;
  c.frame_size = fs; c.jpeg_quality = q;
  esp_camera_init(&c);
  sensor_t *s = esp_camera_sensor_get();
  if (s) { s->set_aec2(s, 0); applyCamLevel(s, camLevel, fs); applyExposure(s, wantExpMs, fs); }
}

static void videoTask(void *) {
  framesize_t curSize = (framesize_t)wantSize;
  int curQ = wantQuality;
  uint8_t curExp = 0;
  tuneCamera();
  uint32_t lastSensor = sensorFrames, lastSensorMs = millis();
  for (;;) {
    sensor_t *s = esp_camera_sensor_get();
    uint8_t lv = wantLevel <= CAM_LEVEL_TOP ? wantLevel : bestLevel;
    if (s && (curSize != wantSize || curQ != wantQuality || lv != camLevel || curExp != wantExpMs)) {
      curSize = (framesize_t)wantSize; curQ = wantQuality; curExp = wantExpMs;
      s->set_quality(s, curQ);
      applyCamLevel(s, lv, curSize);                 // also re-applies the frame size (it resets the clocks)
      applyExposure(s, curExp, curSize);
    }
    // stall guard: no finished sensor frame for 1 s -> stock speed, and restart the camera
    if (sensorFrames != lastSensor) { lastSensor = sensorFrames; lastSensorMs = millis(); }
    else if (millis() - lastSensorMs > 1000) {
      if (camLevel > 0) { bestLevel = 0; wantLevel = 255; camLevel = 0; }
      restartCamera(curSize, curQ);
      lastSensorMs = millis();
      continue;
    }
    int fd = vidFd;
    bool udp = udpPeerLive();
    if (udp && wantStream) {                         // v0.9: send while the sensor still reads the frame out
      ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(50));
      streamStep(-1);
      continue;
    }
    if (!udp && (fd < 0 || !vidServer)) { vTaskDelay(pdMS_TO_TICKS(20)); continue; }
    if (wantStream) {                                // v0.10: the same for a phone connected straight to the car
      ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(50));
      if (streamStep(fd) != ESP_OK) { if (vidFd == fd) vidFd = -1; httpd_sess_trigger_close(vidServer, fd); }
      continue;
    }
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) { camErrors++; vTaskDelay(pdMS_TO_TICKS(20)); continue; }
    int64_t cap = (int64_t)fb->timestamp.tv_sec * 1000000LL + fb->timestamp.tv_usec;
    esp_err_t err;
    if (udp) {
      err = sendFrameUdp(fb->buf, fb->len, (uint32_t)((esp_timer_get_time() - cap) / 1000));
    } else {
      httpd_ws_frame_t f = {};
      f.type = HTTPD_WS_TYPE_BINARY;
      f.payload = fb->buf;
      f.len = fb->len;
      err = httpd_ws_send_frame_async(vidServer, fd, &f);
    }
    lastFrameBytes = fb->len;
    // frame age on the car: the driver stamps the frame with esp_timer when its readout starts
    int64_t age = esp_timer_get_time() - cap;
    esp_camera_fb_return(fb);
    if (err == ESP_OK) noteAge(age);
    if (err != ESP_OK && udp) { sendErrors++; continue; }   // that frame is lost; the next one goes out whole
    if (err != ESP_OK) {
      // weak link: drop this viewer cleanly so the phone reconnects at once
      sendErrors++;
      vidFd = -1;
      httpd_sess_trigger_close(vidServer, fd);
      continue;
    }
    framesSent++;
  }
}

// ------------------------------------------------------------------ HTTP / WebSocket
static esp_err_t indexHandler(httpd_req_t *req) {
  httpd_resp_set_type(req, "text/html; charset=utf-8");
  httpd_resp_set_hdr(req, "Cache-Control", "no-store");
  return httpd_resp_send(req, INDEX_HTML, HTTPD_RESP_USE_STRLEN);
}

// control packets (binary):
//   0x01 seqLo seqHi steer(int8) throttle(int8) flags  -> drive (flags bit0 = lights)
//   0x02 + 8 bytes                                      -> ping, echoed back unchanged
//   0x03 framesize quality [level] [stream] [expMs]      -> video settings (v0.9: camera speed level 0-2 or 255 auto,
//                                                           stream 1/0: send frames during readout; v0.10: fixed exposure)
//   0x04 pinLo pinHi op a b                              -> race control (v0.4)
//        op 1: speed class a (0 ROOKIE, 1 PRO, 2 RACE, 3 OPEN)
//        op 2: calibration a|b<<8 = mm/s per volt (200..1500)
//        5 wrong PINs lock race control for 60 s. Settings are kept in NVS.
static int raceControl(const uint8_t *b, char *msg, size_t cap) {
  uint32_t now = millis();
  const char *res = "bad";
  if ((int32_t)(rcLockUntil - now) > 0) res = "locked";
  else if ((uint16_t)(b[1] | b[2] << 8) != RC_PIN) {
    if (++rcBad >= 5) { rcBad = 0; rcLockUntil = now + 60000; }
    res = "pin";
  } else {
    rcBad = 0;
    uint16_t val = b[4] | b[5] << 8;
    if (b[3] == 1 && b[4] < N_CLASSES) { speedClass = b[4]; res = "ok"; }
    else if (b[3] == 2 && val >= 200 && val <= 1500) { calMmsPerV = val; res = "ok"; }
    if (res[0] == 'o') nvsDirty = true;             // written from loop(), never in this handler
  }
  return snprintf(msg, cap, "{\"rc\":\"%s\",\"cls\":\"%s\",\"cal\":%u}", res,
                  CLASSES[speedClass].name, (unsigned)calMmsPerV);
}

static esp_err_t ctlHandler(httpd_req_t *req) {
  if (req->method == HTTP_GET) { ctlFd = httpd_req_to_sockfd(req); return ESP_OK; }
  uint8_t buf[16];
  httpd_ws_frame_t f = {};
  f.payload = buf;
  esp_err_t err = httpd_ws_recv_frame(req, &f, sizeof(buf));
  if (err != ESP_OK) return err;
  if (f.type == HTTPD_WS_TYPE_CLOSE) { enterFailsafe(); ctlFd = -1; return ESP_OK; }
  if (f.type != HTTPD_WS_TYPE_BINARY || f.len < 1) return ESP_OK;
  ctlFd = httpd_req_to_sockfd(req);
  switch (buf[0]) {
    case 0x01:
      if (f.len >= 6) applyCommand((int8_t)buf[3], (int8_t)buf[4], buf[5] & 1);
      break;
    case 0x02: {
      httpd_ws_frame_t r = {};
      r.type = HTTPD_WS_TYPE_BINARY; r.payload = buf; r.len = f.len;
      httpd_ws_send_frame(req, &r);
      break;
    }
    case 0x03:
      if (f.len >= 3) {
        uint8_t fs = buf[1];
        if (fs == FRAMESIZE_QVGA || fs == FRAMESIZE_HVGA || fs == FRAMESIZE_VGA) wantSize = (framesize_t)fs;
        wantQuality = constrain((int)buf[2], 8, 40);
        if (f.len >= 4) wantLevel = buf[3] <= CAM_LEVEL_TOP ? buf[3] : 255;   // v0.9: camera speed level, 255 = automatic
        if (f.len >= 5) wantStream = buf[4] != 0;
        if (f.len >= 6) wantExpMs = buf[5] <= 40 ? buf[5] : 0;                 // v0.10: fixed exposure ms, 0 = automatic
      }
      break;
    case 0x04:
      if (f.len >= 6) {
        char msg[96];
        httpd_ws_frame_t r = {};
        r.type = HTTPD_WS_TYPE_TEXT; r.payload = (uint8_t *)msg; r.len = raceControl(buf, msg, sizeof(msg));
        httpd_ws_send_frame(req, &r);
      }
      break;
  }
  return ESP_OK;
}

// ------------------------------------------------------------------ hangar UDP link (v0.8)
static bool seqNewer(uint16_t s) {            // serial-number compare: s is after lastSeq (16-bit wrap)
  return !haveSeq || (int16_t)(s - lastSeq) > 0;
}

static void udpSend(const void *p, size_t n) {
  if (!udpHasPeer || udpSock < 0) return;
  struct sockaddr_in to = peerCopy();
  sendto(udpSock, p, n, 0, (struct sockaddr *)&to, sizeof(to));
}

// ------------------------------------------------------------------ lap timing (v0.12)
// The light line is a thin sheet of 38 kHz IR across the road. OUT falls when the car enters it and rises when it leaves.
// The interrupt keeps the two times; it does no radio work. A flash shorter than TIM_MIN_US is noise. After a crossing
// the sensor is ignored for TIM_DEAD_US, so a flicker at the edge of the light cannot count twice.
// 0x20 id(2) boot(2) t0(8) width(4) -> gateway, every TIM_RESEND_MS until it answers 0x20 id(2) boot(2)
// 0x21 + 8 bytes  from the gateway  -> the same 9 bytes + this car's clock (8): how the gateway learns each car's clock
static const uint32_t TIM_MIN_US = 300, TIM_DEAD_US = 500000, TIM_RESEND_MS = 40;
static const int TIM_Q = 8;
struct Crossing { int64_t t0; uint32_t width; uint16_t id; bool used; };
static Crossing timQ[TIM_Q];
static portMUX_TYPE timMux = portMUX_INITIALIZER_UNLOCKED;
static volatile int64_t timIn = 0, timLast = -(int64_t)TIM_DEAD_US;
static volatile uint16_t timCount = 0;
static uint16_t timBoot = 0;

static void IRAM_ATTR timingIsr() {
  int64_t t = esp_timer_get_time();
  portENTER_CRITICAL_ISR(&timMux);
  if (!gpio_get_level((gpio_num_t)PIN_TIMING)) timIn = t;
  else if (timIn && t - timIn >= TIM_MIN_US && timIn - timLast >= TIM_DEAD_US) {
    uint16_t id = ++timCount;
    Crossing &c = timQ[id % TIM_Q];                // full queue: the oldest unconfirmed crossing is overwritten
    c.t0 = timIn; c.width = (uint32_t)(t - timIn); c.id = id; c.used = true;
    timLast = t; timIn = 0;
  } else timIn = 0;
  portEXIT_CRITICAL_ISR(&timMux);
}

static void timingAck(uint16_t id, uint16_t boot) {
  if (boot != timBoot) return;
  portENTER_CRITICAL(&timMux);
  Crossing &c = timQ[id % TIM_Q];
  if (c.used && c.id == id) c.used = false;
  portEXIT_CRITICAL(&timMux);
}

static void timingSend(uint32_t now) {             // from loop()
  static uint32_t last = 0;
  if (now - last < TIM_RESEND_MS || !udpPeerLive()) return;
  last = now;
  Crossing c = {};                                 // the oldest one only, so they always arrive in order
  portENTER_CRITICAL(&timMux);
  for (int i = 0; i < TIM_Q; i++) if (timQ[i].used && (!c.used || timQ[i].t0 < c.t0)) c = timQ[i];
  portEXIT_CRITICAL(&timMux);
  if (!c.used) return;
  uint8_t p[17] = {0x20, (uint8_t)c.id, (uint8_t)(c.id >> 8), (uint8_t)timBoot, (uint8_t)(timBoot >> 8)};
  memcpy(p + 5, &c.t0, 8);
  memcpy(p + 13, &c.width, 4);
  udpSend(p, sizeof(p));
}

static void timingStart() {
  timBoot = (uint16_t)esp_random();
  pinMode(PIN_TIMING, INPUT_PULLUP);               // no sensor fitted: the pin stays high and nothing happens
  attachInterrupt(digitalPinToInterrupt(PIN_TIMING), timingIsr, CHANGE);
}

// Control datagrams from the gateway, applied the moment they arrive (core 1, above the video task).
//   0x10 key(4, LE)  -> HELLO: the sender becomes the peer if the key is this car's. Replies {"hello":..}.
//   0x01 / 0x02 / 0x03 / 0x04 as on /ctl. Anything from an address other than the peer is ignored.
static void udpTask(void *) {
  uint8_t buf[32];
  for (;;) {
    struct sockaddr_in from;
    socklen_t fl = sizeof(from);
    int n = recvfrom(udpSock, buf, sizeof(buf), 0, (struct sockaddr *)&from, &fl);
    if (n < 1) continue;
    bool fromPeer = udpHasPeer && from.sin_addr.s_addr == udpPeer.sin_addr.s_addr && from.sin_port == udpPeer.sin_port;
    if (buf[0] == 0x10) {
      if (n >= 5 && (uint32_t)(buf[1] | buf[2] << 8 | buf[3] << 16 | (uint32_t)buf[4] << 24) == HANGAR_KEY) {
        if (!fromPeer) { taskENTER_CRITICAL(&udpMux); udpPeer = from; taskEXIT_CRITICAL(&udpMux); haveSeq = false; }
        else if (millis() - lastCmdMs > FAILSAFE_MS) haveSeq = false;   // a restarted gateway on the same port starts its seq again
        udpHasPeer = true; udpSeenMs = millis();
        char msg[64];
        int k = snprintf(msg, sizeof(msg), "{\"hello\":\"%s\",\"fw\":\"%s\"}", CAR_ID, FW_VERSION);
        udpSend(msg, k);
      }
      continue;
    }
    if (!fromPeer) continue;
    udpSeenMs = millis();
    switch (buf[0]) {
      case 0x01:
        if (n >= 6) {
          uint16_t seq = buf[1] | buf[2] << 8;
          if (!seqNewer(seq)) { udpStale++; break; }        // reordered on the way: a newer command already applied
          lastSeq = seq; haveSeq = true;
          applyCommand((int8_t)buf[3], (int8_t)buf[4], buf[5] & 1);
        }
        break;
      case 0x02:
        udpSend(buf, n);
        break;
      case 0x03:
        if (n >= 3) {
          uint8_t fs = buf[1];
          if (fs == FRAMESIZE_QVGA || fs == FRAMESIZE_HVGA || fs == FRAMESIZE_VGA) wantSize = (framesize_t)fs;
          wantQuality = constrain((int)buf[2], 8, 40);
          if (n >= 4) wantLevel = buf[3] <= CAM_LEVEL_TOP ? buf[3] : 255;
          if (n >= 5) wantStream = buf[4] != 0;
          if (n >= 6) wantExpMs = buf[5] <= 40 ? buf[5] : 0;
        }
        break;
      case 0x04:
        if (n >= 6) { char msg[96]; int k = raceControl(buf, msg, sizeof(msg)); udpSend(msg, k); }
        break;
      case 0x20:
        if (n >= 5) timingAck(buf[1] | buf[2] << 8, buf[3] | buf[4] << 8);
        break;
      case 0x21:
        if (n == 9) { int64_t t = esp_timer_get_time(); memcpy(buf + 9, &t, 8); udpSend(buf, 17); }
        break;
    }
  }
}

static bool udpStart() {
  udpSock = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
  if (udpSock < 0) return false;
  struct sockaddr_in a = {};
  a.sin_family = AF_INET; a.sin_port = htons(UDP_PORT); a.sin_addr.s_addr = htonl(INADDR_ANY);
  if (bind(udpSock, (struct sockaddr *)&a, sizeof(a)) < 0) { close(udpSock); udpSock = -1; return false; }
  int tos = 0xB8;                                 // DSCP EF: IP precedence 5 = the Wi-Fi video queue (AC_VI): ahead of normal traffic, and still aggregated (voice is not)
  setsockopt(udpSock, IPPROTO_IP, IP_TOS, &tos, sizeof(tos));
  xTaskCreatePinnedToCore(udpTask, "udp", 4096, nullptr, 6, nullptr, 1);
  return true;
}

static esp_err_t vidHandler(httpd_req_t *req) {
  if (req->method == HTTP_GET) { vidFd = httpd_req_to_sockfd(req); return ESP_OK; }
  uint8_t buf[8];
  httpd_ws_frame_t f = {};
  f.payload = buf;
  if (httpd_ws_recv_frame(req, &f, sizeof(buf)) == ESP_OK && f.type == HTTPD_WS_TYPE_CLOSE) vidFd = -1;
  return ESP_OK;
}

static void onClose(httpd_handle_t, int fd) {
  if (fd == ctlFd) { ctlFd = -1; enterFailsafe(); }
  if (fd == vidFd) vidFd = -1;
  close(fd);
}

// Every socket: no Nagle. A video frame is several TCP segments; with Nagle on, the last short segment waits for
// the ACK of the ones before it, and a phone that delays its ACK (40-200 ms) holds the whole frame that long.
static esp_err_t onOpen(httpd_handle_t, int fd) {
  int one = 1;
  setsockopt(fd, IPPROTO_TCP, TCP_NODELAY, &one, sizeof(one));
  int tos = 0xB8;                                 // v0.10: the Wi-Fi video queue, as on the UDP link
  setsockopt(fd, IPPROTO_IP, IP_TOS, &tos, sizeof(tos));
  return ESP_OK;
}

static void startServers() {
  httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
  cfg.server_port = 80;
  cfg.ctrl_port = 32768;
  cfg.max_open_sockets = 4;
  cfg.lru_purge_enable = true;
  cfg.close_fn = onClose;
  cfg.open_fn = onOpen;
  cfg.task_priority = tskIDLE_PRIORITY + 6;    // control beats video
  if (httpd_start(&ctlServer, &cfg) == ESP_OK) {
    httpd_uri_t idx = {};
    idx.uri = "/"; idx.method = HTTP_GET; idx.handler = indexHandler;
    httpd_register_uri_handler(ctlServer, &idx);
    httpd_uri_t ws = {};
    ws.uri = "/ctl"; ws.method = HTTP_GET; ws.handler = ctlHandler; ws.is_websocket = true;
    httpd_register_uri_handler(ctlServer, &ws);
  }
  httpd_config_t vcfg = HTTPD_DEFAULT_CONFIG();
  vcfg.server_port = 81;
  vcfg.ctrl_port = 32769;
  vcfg.max_open_sockets = 2;
  vcfg.lru_purge_enable = true;
  vcfg.close_fn = onClose;
  vcfg.open_fn = onOpen;
  vcfg.task_priority = tskIDLE_PRIORITY + 4;
  if (httpd_start(&vidServer, &vcfg) == ESP_OK) {
    httpd_uri_t ws = {};
    ws.uri = "/video"; ws.method = HTTP_GET; ws.handler = vidHandler; ws.is_websocket = true;
    httpd_register_uri_handler(vidServer, &ws);
  }
}

// ------------------------------------------------------------------ telemetry
// Chip temperature (internal sensor, +-few C). The XIAO streams camera + Wi-Fi inside a closed 1:43 shell next to
// the LiPo: nothing in the design measured heat yet, so the car reports it (skill esp32-emc-and-enclosure).
static volatile float chipC = 0;
static void sampleTemp() { chipC = temperatureRead(); }

static float batteryVolts() {
  uint32_t mv = analogReadMilliVolts(PIN_BATT);
  return mv * 2 / 1000.0f;                        // 100k/100k divider
}

// Filtered cell voltage for the speed cap. Under 2.5 V means no divider is fitted: then
// the cap assumes a full cell, so the car can only be slower than the cap, never faster.
static void sampleBattery() {
  float v = batteryVolts();
  if (v < 2.5f || v > 4.5f) { vbatMeasured = false; vbat = VBAT_ASSUME; return; }
  vbat = vbatMeasured ? vbat + (v - vbat) * 0.05f : v;
  vbatMeasured = true;
}

// Runs inside the control server's task (httpd_queue_work), so it never writes to the control socket at the
// same moment as a reply from the receive handler.
static void sendTelemetryWork(void *);
static int buildTelemetry(char *msg, size_t cap);
static void sendTelemetry() {
  if (udpPeerLive()) {                            // the hangar gateway: one datagram, no task hop needed
    char msg[600];
    udpSend(msg, buildTelemetry(msg, sizeof(msg)));
  } else if (ctlFd >= 0 && ctlServer) {
    httpd_queue_work(ctlServer, sendTelemetryWork, nullptr);
  }
}
static void sendTelemetryWork(void *) {
  int fd = ctlFd;
  if (fd < 0 || !ctlServer) return;
  char msg[600];
  int n = buildTelemetry(msg, sizeof(msg));
  httpd_ws_frame_t f = {};
  f.type = HTTPD_WS_TYPE_TEXT; f.payload = (uint8_t *)msg; f.len = n;
  if (httpd_ws_send_frame_async(ctlServer, fd, &f) != ESP_OK) ctlFd = -1;
}
static int buildTelemetry(char *msg, size_t cap) {
  static uint32_t lastFrames = 0, lastMs = 0, lastMs0 = 0;
  uint32_t now = millis();
  float fps = lastMs ? (framesSent - lastFrames) * 1000.0f / (now - lastMs) : 0;
  lastFrames = framesSent; lastMs = now;
  int rssi = 0;
  if (WiFi.getMode() & WIFI_MODE_STA) rssi = WiFi.RSSI();
  else {
    wifi_sta_list_t list;
    if (esp_wifi_ap_get_sta_list(&list) == ESP_OK && list.num > 0) rssi = list.sta[0].rssi;
  }
  uint32_t an = ageN, aSum = ageSumUs, aMax = ageMaxUs;
  ageN = 0; ageSumUs = 0; ageMaxUs = 0;
  static uint32_t lastSens = 0;
  float sfps = lastMs0 ? (sensorFrames - lastSens) * 1000.0f / (now - lastMs0) : 0;
  lastSens = sensorFrames; lastMs0 = now;
  int k = snprintf(msg, cap, "{\"ex\":%u,\"sen\":\"%s\",\"lvl\":%u,\"sfps\":%.1f,\"tune\":[%.1f,%.1f,%.1f],\"strm\":%d,\"bad\":%u,",
      (unsigned)wantExpMs, sensorName(), (unsigned)camLevel, sfps, tuneFps[0], tuneFps[1], tuneFps[2], wantStream ? 1 : 0, (unsigned)camBad);
  if (k < 0 || (size_t)k >= cap) return 0;
  return k + snprintf(msg + k, cap - k,
      "\"udp\":%d,\"stale\":%u,\"ff\":%u,\"tc\":%.0f,\"age\":%u,\"agx\":%u,\"fps\":%.1f,\"kb\":%u,\"bat\":%.2f,\"rssi\":%d,\"fs\":%d,\"heap\":%u,\"cam\":%u,\"tx\":%u,\"cr\":%u,"
      "\"cls\":\"%s\",\"cap\":%u,\"v\":%d,\"st\":%d,\"cal\":%u,\"tim\":%u}",
      udpPeerLive() ? 1 : 0, (unsigned)udpStale, (unsigned)udpFragFail, (float)chipC, (unsigned)(an ? aSum / an / 1000 : 0), (unsigned)(aMax / 1000), fps, (unsigned)(lastFrameBytes / 1024), vbatMeasured ? (float)vbat : 0.0f, rssi, failsafe ? 1 : 0,
      (unsigned)(ESP.getFreeHeap() / 1024), (unsigned)camErrors, (unsigned)sendErrors, (unsigned)camResets,
      CLASSES[speedClass].name, (unsigned)CLASSES[speedClass].cap, (int)vEst, (int)steerPct, (unsigned)calMmsPerV, (unsigned)timCount);
}

// Called right after WiFi.mode(): the rate setting is only accepted while the radio is stopped.
static void no11b(wifi_interface_t ifx) {
#if NO_11B_RATES
  esp_wifi_stop();
  esp_err_t e = esp_wifi_config_11b_rate(ifx, true);
  esp_wifi_start();
  Serial.printf("wifi: 802.11b rates off: %s\n", esp_err_to_name(e));
#else
  (void)ifx;
#endif
}

// ------------------------------------------------------------------ setup / loop
void setup() {
  Serial.begin(115200);
  pwmInit(PIN_MOTOR_A, CH_MOTOR_A, MOTOR_HZ, MOTOR_BITS);
  pwmInit(PIN_MOTOR_B, CH_MOTOR_B, MOTOR_HZ, MOTOR_BITS);
  pwmInit(PIN_SERVO, CH_SERVO, SERVO_HZ, SERVO_BITS);
  pwmInit(PIN_LIGHT_F, CH_LIGHT_F, LIGHT_HZ, LIGHT_BITS);
  pwmInit(PIN_LIGHT_R, CH_LIGHT_R, LIGHT_HZ, LIGHT_BITS);
  prefs.begin("vexar", false);
  speedClass = prefs.getUChar("cls", DEFAULT_CLASS);
  if (speedClass >= N_CLASSES) speedClass = DEFAULT_CLASS;
  calMmsPerV = prefs.getUShort("cal", CAL_DEFAULT);
  analogSetPinAttenuation(PIN_BATT, ADC_11db);
  sampleBattery();
  enterFailsafe();

  bool camOk = cameraInit();

  if (strlen(STA_SSID)) {
    WiFi.mode(WIFI_STA);
    no11b(WIFI_IF_STA);
    WiFi.begin(STA_SSID, STA_PASS);
    for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(250);
    WiFi.persistent(false);                       // no flash write on every reconnect
    WiFi.setAutoReconnect(true);                  // the core reconnects with its own back-off; never WiFi.begin() in a loop
    WiFi.onEvent([](WiFiEvent_t, WiFiEventInfo_t info) {
      enterFailsafe();                            // link gone: stop now, do not wait for the 250 ms failsafe
      Serial.printf("wifi: disconnected, reason %d\n", info.wifi_sta_disconnected.reason);
    }, ARDUINO_EVENT_WIFI_STA_DISCONNECTED);
  }
  if (!strlen(STA_SSID) || WiFi.status() != WL_CONNECTED) {
    WiFi.mode(WIFI_AP);
    no11b(WIFI_IF_AP);
    WiFi.softAP(AP_SSID, AP_PASS, AP_CHANNEL, 0, 1);
  }
  WiFi.setSleep(false);
  esp_wifi_set_ps(WIFI_PS_NONE);                  // latency: never doze the radio
  // 20 MHz channel: with several cars in one room, 40 MHz channels overlap each other and retries climb
  esp_wifi_set_bandwidth((WiFi.getMode() & WIFI_MODE_STA) ? WIFI_IF_STA : WIFI_IF_AP, WIFI_BW_HT20);

  startServers();
  bool udpOk = udpStart();
  timingStart();
  if (camOk) xTaskCreatePinnedToCore(videoTask, "video", 6144, nullptr, 3, &videoTaskH, 1);   // core 1: core 0 is the radio's

  Serial.printf("VEXAR v" FW_VERSION " %s ready. Class %s. Camera %s. UDP %s:%d. Open http://%s\n", CAR_ID,
                CLASSES[speedClass].name, camOk ? "OK" : "FAILED", udpOk ? "on" : "FAILED", UDP_PORT,
                (WiFi.getMode() & WIFI_MODE_STA) ? WiFi.localIP().toString().c_str()
                                                 : WiFi.softAPIP().toString().c_str());
}

void loop() {
  static uint32_t lastTel = 0, lastBat = 0, lastTemp = 0;
  uint32_t now = millis();
  if (!failsafe && now - lastCmdMs > FAILSAFE_MS) enterFailsafe();
  driveUpdate(now);                               // speed model, slew and steering assist
  if (now - lastBat >= 100) { lastBat = now; sampleBattery(); }
  if (now - lastTemp >= 2000) { lastTemp = now; sampleTemp(); }
  // a flash write stalls the cache on both cores (video and Wi-Fi with it): only while the car is stopped
  if (nvsDirty && (failsafe || cmdThrottle == 0)) { nvsDirty = false; prefs.putUChar("cls", speedClass); prefs.putUShort("cal", calMmsPerV); }
  if (now - lastTel >= 500) { lastTel = now; sendTelemetry(); }
  timingSend(now);
  updateLights(now);
  delay(5);
}
