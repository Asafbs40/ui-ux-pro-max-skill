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
#include "web.h"

// ------------------------------------------------------------------ config
#define FW_VERSION    "0.3"
#define CAR_ID        "001"
#define AP_SSID       "VEXAR-" CAR_ID
#define AP_PASS       "vexar2026"        // 8+ chars; change per car
#define AP_CHANNEL    6
// Leave STA_SSID empty to run as its own access point (lowest latency for Gate 0).
#define STA_SSID      ""
#define STA_PASS      ""

#define FAILSAFE_MS   250                 // no command for this long -> stop
#define THROTTLE_MAX  70                  // % cap while testing; raise later
#define SERVO_CENTER_US 1500
#define SERVO_RANGE_US  450               // +/- from centre at full lock
#define SERVO_TRIM_US   0                 // fine centre trim
#define SERVO_REVERSE   false
#define MOTOR_REVERSE   false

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

static httpd_handle_t ctlServer = nullptr, vidServer = nullptr;
static volatile int ctlFd = -1, vidFd = -1;
static volatile uint32_t framesSent = 0, lastFrameBytes = 0;
static volatile uint32_t camErrors = 0, sendErrors = 0, camResets = 0;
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

static void setThrottle(int8_t t) {            // -100..100, + = forward
  if (MOTOR_REVERSE) t = -t;
  int v = constrain((int)t, -100, 100) * THROTTLE_MAX / 100;
  uint32_t full = (1u << MOTOR_BITS) - 1;
  uint32_t duty = (uint32_t)abs(v) * full / 100;
  if (v > 0) {        // DRV8833: IN1 PWM, IN2 low = forward, fast decay
    pwmWrite(PIN_MOTOR_A, CH_MOTOR_A, duty);
    pwmWrite(PIN_MOTOR_B, CH_MOTOR_B, 0);
  } else if (v < 0) {
    pwmWrite(PIN_MOTOR_A, CH_MOTOR_A, 0);
    pwmWrite(PIN_MOTOR_B, CH_MOTOR_B, duty);
  } else {            // both high = brake
    pwmWrite(PIN_MOTOR_A, CH_MOTOR_A, full);
    pwmWrite(PIN_MOTOR_B, CH_MOTOR_B, full);
  }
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
  setSteer(steer);
  setThrottle(throttle);
  updateLights(now);
}

static void enterFailsafe() {
  failsafe = true;
  cmdThrottle = 0;
  setThrottle(0);
  setSteer(0);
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
  if (s) { s->set_vflip(s, 0); s->set_hmirror(s, 0); }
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
    esp_camera_fb_return(fb);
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

static void startServers() {
  httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
  cfg.server_port = 80;
  cfg.ctrl_port = 32768;
  cfg.max_open_sockets = 4;
  cfg.lru_purge_enable = true;
  cfg.close_fn = onClose;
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
  vcfg.task_priority = tskIDLE_PRIORITY + 4;
  if (httpd_start(&vidServer, &vcfg) == ESP_OK) {
    httpd_uri_t ws = {};
    ws.uri = "/video"; ws.method = HTTP_GET; ws.handler = vidHandler; ws.is_websocket = true;
    httpd_register_uri_handler(vidServer, &ws);
  }
}

// ------------------------------------------------------------------ telemetry
static float batteryVolts() {
  uint32_t mv = analogReadMilliVolts(PIN_BATT);
  return mv * 2 / 1000.0f;                        // 100k/100k divider
}

static void sendTelemetry() {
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
  char msg[200];
  int n = snprintf(msg, sizeof(msg),
      "{\"fps\":%.1f,\"kb\":%u,\"bat\":%.2f,\"rssi\":%d,\"fs\":%d,\"heap\":%u,\"cam\":%u,\"tx\":%u,\"cr\":%u}",
      fps, (unsigned)(lastFrameBytes / 1024), batteryVolts(), rssi, failsafe ? 1 : 0,
      (unsigned)(ESP.getFreeHeap() / 1024), (unsigned)camErrors, (unsigned)sendErrors, (unsigned)camResets);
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
  enterFailsafe();
  analogSetPinAttenuation(PIN_BATT, ADC_11db);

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

  startServers();
  if (camOk) xTaskCreatePinnedToCore(videoTask, "video", 6144, nullptr, 3, nullptr, 0);

  Serial.printf("VEXAR v" FW_VERSION " %s ready. Camera %s. Open http://%s\n", CAR_ID, camOk ? "OK" : "FAILED",
                (WiFi.getMode() & WIFI_MODE_STA) ? WiFi.localIP().toString().c_str()
                                                 : WiFi.softAPIP().toString().c_str());
}

void loop() {
  static uint32_t lastTel = 0;
  uint32_t now = millis();
  if (!failsafe && now - lastCmdMs > FAILSAFE_MS) enterFailsafe();
  if (now - lastTel >= 500) { lastTel = now; sendTelemetry(); }
  updateLights(now);
  delay(5);
}
