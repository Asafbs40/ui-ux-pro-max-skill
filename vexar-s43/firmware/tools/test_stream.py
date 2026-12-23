"""Host test of the v0.9 streaming sender (streamStep in vexar_car.ino), without hardware.

The function text is cut out of the sketch as it is, compiled with g++ against small stubs (the camera driver's
frame buffer, the UDP send, the clock), and driven the way the patched driver drives it: one call per 1 KB chunk.
Checks: fragments leave before the frame ends, the count is 0 until the last fragment, the frame ends at the JPEG
end marker even when FF and D9 sit in different chunks, bytes after the marker are never sent, a newer frame
replaces an unfinished one, an abandoned frame stops, and a failed send stops the frame.
Run: python3 firmware/tools/test_stream.py   (needs g++)
"""
import os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
INO = os.path.join(HERE, "..", "vexar_car", "vexar_car.ino")
src = open(INO).read()
a = src.index("static void noteAge(int64_t age)")
b = src.index("// Boot measurement")
body = src[a:b]

HARNESS = r'''
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <string>
typedef int esp_err_t;
#define ESP_OK 0
#define ESP_FAIL -1
#define VID_CHUNK 1400
struct timeval_ { long tv_sec; long tv_usec; };
struct camera_fb_t { uint8_t *buf; size_t len; timeval_ timestamp; };
typedef int portMUX_TYPE;
#define portENTER_CRITICAL(x)
#define portEXIT_CRITICAL(x)
static portMUX_TYPE camMux;
static struct { const camera_fb_t *fb; size_t len; uint32_t seq; int what; } camLive = {nullptr, 0, 0, 3};
static volatile uint32_t framesSent = 0, lastFrameBytes = 0, sendErrors = 0, ageSumUs = 0, ageN = 0, ageMaxUs = 0;
static uint16_t vidFrameId = 0;
static int64_t nowUs = 1000000;
static int64_t esp_timer_get_time() { return nowUs; }
struct Frag { uint16_t fid; uint8_t idx, n; std::string data; };
static std::vector<Frag> out;
static int failAt = -1;
static esp_err_t sendFragUdp(uint16_t fid, uint8_t idx, uint8_t n, const uint8_t *d, size_t k, uint32_t) {
  if ((int)out.size() == failAt) { failAt = -1; return ESP_FAIL; }
  out.push_back({fid, idx, n, std::string((const char *)d, k)}); return ESP_OK;
}
BODY
// --- driver emulation: frame bytes arrive 1 KB at a time
static camera_fb_t fbs[2];
static void hook(camera_fb_t *fb, int what) { if (what == 0) camLive.seq++; camLive.fb = fb; camLive.len = fb->len; camLive.what = what; }
static std::string jpeg(size_t n, uint8_t seed) {           // SOI ... data with no FF D9 ... EOI
  std::string s("\xFF\xD8", 2);
  for (size_t i = 0; s.size() < n - 2; i++) { uint8_t c = (uint8_t)(i * 7 + seed); if (c == 0xFF) c = 0xFE; s.push_back((char)c); }
  s.append("\xFF\xD9", 2); return s;
}
static int fails = 0;
#define CHECK(c, m) do { if (!(c)) { printf("FAIL %s\n", m); fails++; } else printf("ok   %s\n", m); } while (0)
static std::string joined(uint16_t fid) { std::string r; for (auto &f : out) if (f.fid == fid) r += f.data; return r; }

// deliver frame bytes `img` (+ `pad` bytes of junk after it, as the DMA does) in chunks; split the last chunk at `cut`
static void feed(camera_fb_t *fb, const std::string &img, size_t pad, size_t chunk, bool finish, size_t stopAfter = 1 << 30) {
  static uint8_t mem[2][65536]; fb->buf = mem[fb - fbs]; fb->len = 0;
  std::string all = img + std::string(pad, '\x00');
  memcpy(fb->buf, all.data(), all.size());
  size_t c = 0;
  while (fb->len < all.size() && c < stopAfter) {
    fb->len = std::min(all.size(), fb->len + chunk);
    hook(fb, c == 0 ? 0 : 1); streamStep(); c++;
  }
  if (finish) { hook(fb, 2); streamStep(); }
}

int main() {
  // 1. a 9000-byte frame: 6 full fragments go out during readout, the 7th at the end marker, before VSYNC
  std::string j1 = jpeg(9000, 1);
  feed(&fbs[0], j1, 600, 1024, false);
  CHECK(framesSent == 1, "frame complete at the end marker, before the driver's end-of-frame");
  uint16_t f1 = out.back().fid;
  CHECK(joined(f1) == j1, "fragments rebuild the JPEG exactly, junk after FF D9 not sent");
  bool zeros = true; for (size_t i = 0; i + 1 < out.size(); i++) zeros &= out[i].n == 0;
  CHECK(zeros && out.back().n == out.size() && out.size() == 7, "count 0 until the last fragment, which carries 7");
  size_t before = out.size(); hook(&fbs[0], 2); streamStep();
  CHECK(out.size() == before && framesSent == 1, "the driver's end-of-frame after it sends nothing more");

  // 2. end marker split across two chunks (FF ends one chunk, D9 starts the next)
  out.clear();
  std::string j2 = jpeg(2049, 3);                          // FF at index 2047 = last byte of chunk 2
  feed(&fbs[1], j2, 100, 1024, true);
  CHECK(framesSent == 2 && joined(out.back().fid) == j2, "end marker split across chunks found");

  // 3. a newer frame starts before the old one finished: old one dropped, new one whole
  out.clear();
  std::string j3 = jpeg(6000, 5), j4 = jpeg(5000, 9);
  feed(&fbs[0], j3, 0, 1024, false, 3);                     // 3 KB of frame 3, then frame 4 begins
  uint16_t f3 = out.empty() ? 0 : out.back().fid;
  feed(&fbs[1], j4, 50, 1024, true);
  uint16_t f4 = out.back().fid;
  CHECK(f4 != f3 && joined(f4) == j4 && framesSent == 3, "newer frame replaces an unfinished one");

  // 4. abandoned frame (bad SOI / overflow): nothing more sent
  out.clear();
  feed(&fbs[0], jpeg(4000, 11), 0, 1024, false, 2);
  hook(&fbs[0], 3); streamStep();
  size_t n4 = out.size(); fbs[0].len += 1024; hook(&fbs[0], 1); streamStep();
  CHECK(out.size() == n4 && framesSent == 3, "abandoned frame stops");

  // 5. a failed send stops that frame; the next frame goes out whole
  out.clear(); failAt = 1;
  feed(&fbs[1], jpeg(5000, 13), 0, 1024, true);
  CHECK(framesSent == 3 && sendErrors == 1, "failed send drops only that frame");
  std::string j6 = jpeg(3000, 17);
  feed(&fbs[0], j6, 10, 1024, true);
  CHECK(framesSent == 4 && joined(out.back().fid) == j6, "next frame whole after a failure");

  // 6. a frame that ends without an end marker is not counted
  out.clear();
  std::string bad = jpeg(3000, 19); bad.resize(2990);
  feed(&fbs[1], bad, 0, 1024, true);
  CHECK(framesSent == 4, "frame without end marker not counted");
  printf("%s\n", fails ? "FAILED" : "ALL PASS");
  return fails ? 1 : 0;
}
'''
with tempfile.TemporaryDirectory() as d:
    c = os.path.join(d, "t.cpp")
    open(c, "w").write(HARNESS.replace("BODY", body))
    exe = os.path.join(d, "t")
    r = subprocess.run(["g++", "-std=c++17", "-Wall", "-o", exe, c], capture_output=True, text=True)
    if r.returncode:
        print(r.stderr[-3000:])
        sys.exit(2)
    sys.exit(subprocess.run([exe]).returncode)
