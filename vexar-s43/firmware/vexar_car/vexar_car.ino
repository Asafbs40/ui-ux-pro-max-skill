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
 *
 * Wiring (XIAO pin -> part):
 *   D0  (GPIO1) -> front lights (white LEDs, 220R each)
 *   D1  (GPIO2) -> steering servo signal
 *   D2  (GPIO3) -> DRV8833 AIN1
 *   D3  (GPIO4) -> DRV8833 AIN2      (AOUT1/AOUT2 -> 8520 motor)
 *   D4  (GPIO5) -> rear lights (red LEDs, 220R each)
 *   D5  (GPIO6) -> battery sense: BAT+ -100k- D5 -100k- GND (optional)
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
#include <lwip/sockets.h>
#include "web.h"

// ------------------------------------------------------------------ config
#define FW_VERSION    "0.7"
#define CAR_ID        "001"
#define AP_SSID       "VEXAR-" CAR_ID
#define AP_PASS       "vexar2026"        // 8+ chars; change per car
#define AP_CHANNEL    6
// Leave STA_SSID empty to run as its own access point (lowest latency for Gate 0).
#define STA_SSID      ""
#define STA_PASS      ""

#define FAILSAFE_MS   250                 // no command for this long -> stop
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
#define CAL_DEFAULT     420               // mm/s of top speed per volt across the motor; measure per car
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

// ------------------------------------------------------------------ pins
#define PIN_LIGHT_F   1
#define PIN_SERVO     2
#define PIN_MOTOR_A   3
#define PIN_MOTOR_B   4
#define PIN_LIGHT_R   5
#define PIN_BATT      6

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
static volatile int wantQuality = 14;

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
  if (c.aSafe && !failsafe && target >= 0 && target < vEst) {   // lift-off / brake: stay inside the rear friction circle
    float v = vEst / 1000.0f;
    float aLat = v * v * tanf(fabsf(steerOutFrac) * LOCK_DEG * 0.0174533f) / WB_M;
    float muG = MU_EST * 9.81f;
    float aMax = REAR_BRAKE_SHARE * sqrtf(fmaxf(0.0f, muG * muG - aLat * aLat));
    target = fmaxf(target, vEst - aMax * 1000.0f * VEST_TAU_DN);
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
static bool cameraInit() {
  camera_config_t c = {};
  c.ledc_channel = LEDC_CHANNEL_0;
  c.ledc_timer = LEDC_TIMER_0;
  c.pin_d0 = CAM_PIN_D0; c.pin_d1 = CAM_PIN_D1; c.pin_d2 = CAM_PIN_D2; c.pin_d3 = CAM_PIN_D3;
  c.pin_d4 = CAM_PIN_D4; c.pin_d5 = CAM_PIN_D5; c.pin_d6 = CAM_PIN_D6; c.pin_d7 = CAM_PIN_D7;
  c.pin_xclk = CAM_PIN_XCLK; c.pin_pclk = CAM_PIN_PCLK; c.pin_vsync = CAM_PIN_VSYNC; c.pin_href = CAM_PIN_HREF;
  c.pin_sccb_sda = CAM_PIN_SIOD; c.pin_sccb_scl = CAM_PIN_SIOC;
  c.pin_pwdn = -1; c.pin_reset = -1;
  c.xclk_freq_hz = 20000000;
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
    s->set_aec2(s, 0);      // night mode off: in low light the OV2640 would otherwise lengthen frames (fps and delay)
  }
  return true;
}

// video task: push the newest JPEG to the one connected viewer
static void videoTask(void *) {
  framesize_t curSize = FRAMESIZE_QVGA;
  int curQ = wantQuality;
  for (;;) {
    int fd = vidFd;
    if (fd < 0 || !vidServer) { vTaskDelay(pdMS_TO_TICKS(20)); continue; }
    sensor_t *s = esp_camera_sensor_get();
    if (s && (curSize != wantSize || curQ != wantQuality)) {
      curSize = wantSize; curQ = wantQuality;
      s->set_framesize(s, curSize);
      s->set_quality(s, curQ);
    }
    camera_fb_t *fb = esp_camera_fb_get();
    if (!fb) {
      // camera stalled (loose ribbon, heat, brown-out): after ~1 s of misses, restart it
      static int misses = 0;
      camErrors++;
      if (++misses >= 20) {
        misses = 0; camResets++;
        esp_camera_deinit();
        vTaskDelay(pdMS_TO_TICKS(100));
        camera_config_t c = camCfg;
        c.frame_size = curSize; c.jpeg_quality = curQ;
        esp_camera_init(&c);
      }
      vTaskDelay(pdMS_TO_TICKS(50));
      continue;
    }
    httpd_ws_frame_t f = {};
    f.type = HTTPD_WS_TYPE_BINARY;
    f.payload = fb->buf;
    f.len = fb->len;
    esp_err_t err = httpd_ws_send_frame_async(vidServer, fd, &f);
    lastFrameBytes = fb->len;
    // frame age on the car: the driver stamps the frame with esp_timer when it is captured
    int64_t age = esp_timer_get_time() - ((int64_t)fb->timestamp.tv_sec * 1000000LL + fb->timestamp.tv_usec);
    esp_camera_fb_return(fb);
    if (err == ESP_OK && age > 0 && age < 2000000) {
      ageSumUs += (uint32_t)age; ageN++;
      if ((uint32_t)age > ageMaxUs) ageMaxUs = (uint32_t)age;
    }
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
//   0x03 framesize quality                               -> video settings
//   0x04 pinLo pinHi op a b                              -> race control (v0.4)
//        op 1: speed class a (0 ROOKIE, 1 PRO, 2 RACE, 3 OPEN)
//        op 2: calibration a|b<<8 = mm/s per volt (200..1500)
//        5 wrong PINs lock race control for 60 s. Settings are kept in NVS.
static void raceControl(httpd_req_t *req, const uint8_t *b) {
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
  char msg[96];
  int n = snprintf(msg, sizeof(msg), "{\"rc\":\"%s\",\"cls\":\"%s\",\"cal\":%u}", res,
                   CLASSES[speedClass].name, (unsigned)calMmsPerV);
  httpd_ws_frame_t r = {};
  r.type = HTTPD_WS_TYPE_TEXT; r.payload = (uint8_t *)msg; r.len = n;
  httpd_ws_send_frame(req, &r);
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
      }
      break;
    case 0x04:
      if (f.len >= 6) raceControl(req, buf);
      break;
  }
  return ESP_OK;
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
static void sendTelemetry() {
  if (ctlFd >= 0 && ctlServer) httpd_queue_work(ctlServer, sendTelemetryWork, nullptr);
}
static void sendTelemetryWork(void *) {
  static uint32_t lastFrames = 0, lastMs = 0;
  uint32_t now = millis();
  float fps = lastMs ? (framesSent - lastFrames) * 1000.0f / (now - lastMs) : 0;
  lastFrames = framesSent; lastMs = now;
  int fd = ctlFd;
  if (fd < 0 || !ctlServer) return;
  int rssi = 0;
  if (WiFi.getMode() & WIFI_MODE_STA) rssi = WiFi.RSSI();
  else {
    wifi_sta_list_t list;
    if (esp_wifi_ap_get_sta_list(&list) == ESP_OK && list.num > 0) rssi = list.sta[0].rssi;
  }
  uint32_t an = ageN, aSum = ageSumUs, aMax = ageMaxUs;
  ageN = 0; ageSumUs = 0; ageMaxUs = 0;
  char msg[320];
  int n = snprintf(msg, sizeof(msg),
      "{\"tc\":%.0f,\"age\":%u,\"agx\":%u,\"fps\":%.1f,\"kb\":%u,\"bat\":%.2f,\"rssi\":%d,\"fs\":%d,\"heap\":%u,\"cam\":%u,\"tx\":%u,\"cr\":%u,"
      "\"cls\":\"%s\",\"cap\":%u,\"v\":%d,\"st\":%d,\"cal\":%u}",
      (float)chipC, (unsigned)(an ? aSum / an / 1000 : 0), (unsigned)(aMax / 1000), fps, (unsigned)(lastFrameBytes / 1024), vbatMeasured ? (float)vbat : 0.0f, rssi, failsafe ? 1 : 0,
      (unsigned)(ESP.getFreeHeap() / 1024), (unsigned)camErrors, (unsigned)sendErrors, (unsigned)camResets,
      CLASSES[speedClass].name, (unsigned)CLASSES[speedClass].cap, (int)vEst, (int)steerPct, (unsigned)calMmsPerV);
  httpd_ws_frame_t f = {};
  f.type = HTTPD_WS_TYPE_TEXT; f.payload = (uint8_t *)msg; f.len = n;
  if (httpd_ws_send_frame_async(ctlServer, fd, &f) != ESP_OK) ctlFd = -1;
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
    WiFi.begin(STA_SSID, STA_PASS);
    for (int i = 0; i < 40 && WiFi.status() != WL_CONNECTED; i++) delay(250);
  }
  if (!strlen(STA_SSID) || WiFi.status() != WL_CONNECTED) {
    WiFi.mode(WIFI_AP);
    WiFi.softAP(AP_SSID, AP_PASS, AP_CHANNEL, 0, 1);
  }
  WiFi.setSleep(false);
  esp_wifi_set_ps(WIFI_PS_NONE);                  // latency: never doze the radio
  // 20 MHz channel: with several cars in one room, 40 MHz channels overlap each other and retries climb
  esp_wifi_set_bandwidth((WiFi.getMode() & WIFI_MODE_STA) ? WIFI_IF_STA : WIFI_IF_AP, WIFI_BW_HT20);

  startServers();
  if (camOk) xTaskCreatePinnedToCore(videoTask, "video", 6144, nullptr, 3, nullptr, 1);   // core 1: core 0 is the radio's

  Serial.printf("VEXAR v" FW_VERSION " %s ready. Class %s. Camera %s. Open http://%s\n", CAR_ID,
                CLASSES[speedClass].name, camOk ? "OK" : "FAILED",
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
  updateLights(now);
  delay(5);
}
