#version 430
// A dark bedroom seen from the bed. Light from the landing comes in through the gap of a closing door.
// Every pass follows a few light paths per pixel. Light is taken from the gap itself, which keeps noise low.
in vec2 v_uv; out vec4 o;
uniform vec2 uRes, uJit; uniform float uSeed; uniform int uPass;
uniform vec3 uEye; uniform mat3 uAxes; uniform float uTan, uFocus, uLens;
uniform float uDoor, uDoor1;            // how far the door is open, in radians, at shutter open and close
uniform float uLamp, uMoon, uClock, uGlow, uStickers;
uniform vec4 uMan;                      // sideways, distance from the door, lean, 1 = present
uniform float uReach;                   // the hand on the handle
uniform sampler2D uCover, uFace;
uniform int uBounces;
const float PI = 3.14159265; const float DW = 0.80, DH = 2.03;
const vec3 LAMP = vec3(-0.30, 2.26, -0.78); const float LR = 0.13;
const vec4 CB = vec4(-0.95, 1.75, 1.90, 2.70);   // blanket map: x0, z0, width, depth
const vec3 CK = vec3(0.86, 0.735, 2.42); const vec2 CH = vec2(0.170, 0.074); const float CA = 0.34;   // clock centre, half size, turned towards the bed

uint st; float rnd(){ st = st * 747796405u + 2891336453u; uint w = ((st >> ((st >> 28u) + 4u)) ^ st) * 277803737u; return float((w >> 22u) ^ w) / 4294967295.0; }
float h1(float n){ return fract(sin(n) * 43758.5453); }
float n2(vec2 x){ vec2 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f); float n = i.x + i.y * 57.0;
  return mix(mix(h1(n), h1(n + 1.0), f.x), mix(h1(n + 57.0), h1(n + 58.0), f.x), f.y); }
float door;                              // this path's moment in the shutter
vec3 edge(){ return vec3(-DW + DW * cos(door), 0.0, DW * sin(door)); }

bool box(vec3 ro, vec3 rd, vec3 a, vec3 b, inout float t, inout vec3 n){
  vec3 iv = 1.0 / rd, t0 = (a - ro) * iv, t1 = (b - ro) * iv, mn = min(t0, t1), mx = max(t0, t1);
  float n0 = max(max(mn.x, mn.y), mn.z), f0 = min(min(mx.x, mx.y), mx.z);
  if (n0 > f0 || f0 < 1e-4) return false; float q = n0 > 1e-4 ? n0 : f0; if (q >= t) return false; t = q;
  vec3 e = n0 > 1e-4 ? step(vec3(n0), mn) : step(mx, vec3(f0)); n = -sign(rd) * e * (n0 > 1e-4 ? 1.0 : 1.0); n = normalize(n); return true;
}
bool cap(vec3 ro, vec3 rd, vec3 a, vec3 b, float r, inout float t, inout vec3 n){
  vec3 ba = b - a, oa = ro - a; float bb = dot(ba, ba), bd = dot(ba, rd), bo = dot(ba, oa), ro_ = dot(rd, oa), oo = dot(oa, oa);
  float A = bb - bd * bd, B = bb * ro_ - bo * bd, C = bb * oo - bo * bo - r * r * bb, h = B * B - A * C;
  if (h >= 0.0){ float q = (-B - sqrt(h)) / A, y = bo + q * bd;
    if (y > 0.0 && y < bb){ if (q > 1e-4 && q < t){ t = q; n = (oa + q * rd - ba * y / bb) / r; return true; } return false; }
    vec3 oc = y <= 0.0 ? oa : ro - b; float b2 = dot(rd, oc), c2 = dot(oc, oc) - r * r; h = b2 * b2 - c2;
    if (h > 0.0){ q = -b2 - sqrt(h); if (q > 1e-4 && q < t){ t = q; n = (oc + q * rd) / r; return true; } } }
  return false;
}
// someone standing outside, looking in: soft shapes melted together, so the outline is a person's
float smn(float a, float b, float k){ float h = max(k - abs(a - b), 0.0) / k; return min(a, b) - h * h * k * 0.25; }
float sdc(vec3 p, vec3 a, vec3 b, float r0, float r1){ vec3 pa = p - a, ba = b - a; float h = clamp(dot(pa, ba) / dot(ba, ba), 0.0, 1.0); return length(pa - ba * h) - mix(r0, r1, h); }
float sde(vec3 p, vec3 c, vec3 r){ vec3 q = p - c; float k0 = length(q / r), k1 = length(q / (r * r)); return k0 * (k0 - 1.0) / max(k1, 1e-4); }
float body(vec3 p, vec3 kn){
  float l = uMan.z; p -= vec3(uMan.x, 0.0, -uMan.y); kn -= vec3(uMan.x, 0.0, -uMan.y); p.x -= l * smoothstep(0.75, 1.6, p.y) * 0.9;
  kn.x -= l * 0.25;
  // long cardigan with a straight hem, over pyjama trousers
  float d = sdc(p * vec3(1.0, 1.0, 1.35), vec3(0.0, 0.62, 0.0), vec3(0.0, 1.06, 0.0), 0.172, 0.140);
  d = smn(d, sdc(p * vec3(1.0, 1.0, 1.25), vec3(0.0, 1.05, 0.0), vec3(0.0, 1.27, 0.0), 0.138, 0.158), 0.10);
  d = max(d, 0.605 - p.y + 0.012 * sin(p.x * 21.0 + 1.0)) ;
  float g = sdc(p, vec3(-0.078, 0.78, 0.0), vec3(-0.082, 0.42, 0.012), 0.088, 0.066); g = smn(g, sdc(p, vec3(-0.082, 0.42, 0.012), vec3(-0.090, 0.085, -0.010), 0.066, 0.058), 0.04);
  float g2 = sdc(p, vec3(0.080, 0.78, 0.0), vec3(0.092, 0.43, 0.040), 0.088, 0.066); g2 = smn(g2, sdc(p, vec3(0.092, 0.43, 0.040), vec3(0.112, 0.085, 0.010), 0.066, 0.058), 0.04);
  d = min(d, max(min(g, g2), 0.052 - p.y));
  d = min(d, sde(p, vec3(-0.096, 0.036, 0.045), vec3(0.046, 0.036, 0.118))); { vec3 q = p - vec3(0.128, 0.036, 0.062); q.xz = mat2(0.95, 0.31, -0.31, 0.95) * q.xz; d = min(d, sde(q, vec3(0.0), vec3(0.046, 0.036, 0.118))); }   // slippers
  d = smn(d, sdc(p, vec3(-0.120, 1.345, 0.0), vec3(0.120, 1.345, 0.0), 0.060, 0.060), 0.10);                 // shoulders
  d = smn(d, sdc(p, vec3(-0.05, 1.392, -0.01), vec3(0.05, 1.392, -0.01), 0.050, 0.050), 0.08);
  d = smn(d, sdc(p, vec3(0.0, 1.38, 0.0), vec3(0.008, 1.47, 0.018), 0.052, 0.045), 0.06);                     // neck
  vec3 h = p - vec3(0.016, 1.560, 0.030); float t = 0.13; h.xy = mat2(cos(t), sin(t), -sin(t), cos(t)) * h.xy;
  float f = smn(sde(h, vec3(0.0, 0.015, 0.0), vec3(0.072, 0.098, 0.090)), sde(h, vec3(0.0, -0.052, 0.030), vec3(0.050, 0.060, 0.056)), 0.04);
  f = smn(f, sde(h, vec3(0.0, 0.030, -0.018), vec3(0.079, 0.093, 0.098)), 0.03); f = smn(f, sde(h, vec3(0.0, -0.030, -0.040), vec3(0.055, 0.070, 0.056)), 0.03);
  f = smn(f, sde(h, vec3(-0.018, 0.116, -0.058), vec3(0.043, 0.037, 0.043)), 0.016);                           // hair, tied up
  d = smn(d, f, 0.030);
  vec3 sh = vec3(-0.160, 1.325, 0.0), rest = vec3(-0.225, 0.80, 0.03), hand = mix(rest, kn, uReach), el = mix(sh, hand, 0.52) + vec3(-0.035, -0.075, -0.02) * (0.4 + uReach);
  d = smn(d, sdc(p, sh, el, 0.058, 0.052), 0.05); d = smn(d, sdc(p, el, hand, 0.049, 0.033), 0.025); d = smn(d, sdc(p, hand, hand + vec3(0.0, -0.06, 0.02) * (1.0 - uReach) + vec3(-0.03, -0.015, 0.02) * uReach, 0.030, 0.022), 0.02);
  vec3 s2 = vec3(0.160, 1.325, 0.0); d = smn(d, sdc(p, s2, vec3(0.218, 1.06, -0.01), 0.058, 0.052), 0.05); d = smn(d, sdc(p, vec3(0.218, 1.06, -0.01), vec3(0.200, 0.80, 0.045), 0.049, 0.033), 0.03); d = smn(d, sdc(p, vec3(0.200, 0.80, 0.045), vec3(0.196, 0.74, 0.055), 0.030, 0.022), 0.02);
  return d;
}
bool person(vec3 ro, vec3 rd, inout float t, inout vec3 n){
  if (uMan.w < 0.5) return false;
  vec3 kn = edge() + vec3(-0.07 * cos(door), 0.985, -0.07 * sin(door)) + vec3(0.02, 0.0, -0.06);
  vec3 a = vec3(uMan.x - 0.55, 0.0, -uMan.y - 0.30), b = vec3(uMan.x + 0.55, 1.80, -uMan.y + 0.36), iv = 1.0 / rd, t0 = (a - ro) * iv, t1 = (b - ro) * iv, mn = min(t0, t1), mx = max(t0, t1);
  float q = max(max(max(mn.x, mn.y), mn.z), 1e-3), e = min(min(min(mx.x, mx.y), mx.z), t); if (q >= e) return false;
  for (int i = 0; i < 70; i++){ float d = body(ro + rd * q, kn); if (d < 0.0012){ vec3 p = ro + rd * q; vec2 k = vec2(0.003, -0.003);
      n = normalize(k.xyy * body(p + k.xyy, kn) + k.yyx * body(p + k.yyx, kn) + k.yxy * body(p + k.yxy, kn) + k.xxx * body(p + k.xxx, kn)); t = q; return true; }
    q += d * 0.82; if (q > e) return false; }
  return false;
}
bool leaf(vec3 ro, vec3 rd, inout float t, inout vec3 n, out vec2 uv){
  float c = cos(door), s = sin(door); vec3 p = ro - vec3(-DW, 0.0, 0.0);
  vec3 a = vec3(c * p.x + s * p.z, p.y, -s * p.x + c * p.z), d = vec3(c * rd.x + s * rd.z, rd.y, -s * rd.x + c * rd.z); vec3 m = vec3(0.0); uv = vec2(0.0);
  if (!box(a, d, vec3(0.002, 0.009, -0.038), vec3(DW - 0.003, DH - 0.004, 0.003), t, m)) return false;
  vec3 q = a + d * t; uv = q.xy; n = vec3(c * m.x - s * m.z, m.y, s * m.x + c * m.z); return true;
}
float cover(vec2 xz){ vec2 u = (xz - CB.xy) / CB.zw; if (u.x < 0.0 || u.y < 0.0 || u.x > 1.0 || u.y > 1.0) return -1.0; return textureLod(uCover, u, 0.0).r; }
bool duvet(vec3 ro, vec3 rd, inout float t, inout vec3 n){
  vec3 a = vec3(-0.80, 0.24, 1.90), b = vec3(0.80, 0.90, 4.44), iv = 1.0 / rd, t0 = (a - ro) * iv, t1 = (b - ro) * iv, mn = min(t0, t1), mx = max(t0, t1);
  float q0 = max(max(max(mn.x, mn.y), mn.z), 1e-3), q1 = min(min(min(mx.x, mx.y), mx.z), t); if (q0 >= q1) return false;
  float N = 44.0, dq = max((q1 - q0) / N, 0.006), q = q0 + dq * rnd() * 0.9, prev = q0;
  for (int i = 0; i < 60; i++){
    if (q > q1) break; vec3 p = ro + rd * q; float h = cover(p.xz);
    if (h > 0.0 && p.y < h){
      if (h - p.y > 0.12 + abs(rd.y) * dq * 1.5 && i == 0) return false;
      float lo = prev, hi = q; for (int k = 0; k < 7; k++){ float m = 0.5 * (lo + hi); vec3 r = ro + rd * m; if (r.y < cover(r.xz)) hi = m; else lo = m; }
      t = lo; vec3 r = ro + rd * lo; float e = 0.006;
      n = normalize(vec3(cover(r.xz - vec2(e, 0)) - cover(r.xz + vec2(e, 0)), 2.0 * e, cover(r.xz - vec2(0, e)) - cover(r.xz + vec2(0, e)))); return true; }
    prev = q; q += dq * clamp(0.55 + (p.y - max(h, 0.3)) * 9.0, 0.55, 1.8);
  }
  return false;
}
struct Hit { float t; vec3 n; int id; vec2 uv; };   // ids: 0 none 1 wall 2 floor 3 ceiling 4 trim 5 door 6 duvet 7 wood 8 clock 9 landing 10 handle 11 person 12 clock face 13 bed
bool fixtures(vec3 ro, vec3 rd, inout Hit h){
  bool g = false; vec3 m;
  if (box(ro, rd, vec3(0.60, 0.0, 2.12), vec3(1.16, 0.625, 2.62), h.t, m)){ h.n = m; h.id = 7; g = true; }              // bedside table
  if (box(ro, rd, vec3(0.585, 0.625, 2.10), vec3(1.175, 0.650, 2.64), h.t, m)){ h.n = m; h.id = 7; g = true; }
  if (box(ro, rd, vec3(-0.56, 0.0, 2.05), vec3(0.56, 0.42, 4.4), h.t, m)){ h.n = m; h.id = 13; g = true; }
  float c = cos(CA), s = sin(CA); vec3 p = ro - CK, a = vec3(c * p.x + s * p.z, p.y, -s * p.x + c * p.z), d = vec3(c * rd.x + s * rd.z, rd.y, -s * rd.x + c * rd.z);   // the clock
  if (box(a, d, vec3(-CH.x - 0.012, -CH.y - 0.011, -0.05), vec3(CH.x + 0.012, CH.y + 0.012, 0.0), h.t, m)){
    vec3 q = a + d * h.t; h.uv = q.xy / CH * vec2(0.5, 0.5) + 0.5; h.id = (m.z > 0.5 && abs(q.x) < CH.x && abs(q.y) < CH.y) ? 12 : 8; h.n = vec3(c * m.x - s * m.z, m.y, s * m.x + c * m.z); g = true; }
  return g;
}
const vec3 RA = vec3(-1.75, 0.0, 0.0), RB = vec3(2.05, 2.5, 4.55);
Hit room(vec3 ro, vec3 rd){                            // for paths that start inside the room
  Hit h; h.t = 1e9; h.id = 0; h.n = vec3(0, 1, 0); h.uv = vec2(0); vec3 m; vec2 uv;
  vec3 iv = 1.0 / rd, f = max((RA - ro) * iv, (RB - ro) * iv); float q = min(min(f.x, f.y), f.z); vec3 p = ro + rd * q;
  h.t = q; if (f.x <= f.y && f.x <= f.z){ h.n = vec3(-sign(rd.x), 0, 0); h.id = 1; } else if (f.y <= f.z){ h.n = vec3(0, -sign(rd.y), 0); h.id = rd.y < 0.0 ? 2 : 3; } else { h.n = vec3(0, 0, -sign(rd.z)); h.id = 1; }
  if (h.id == 1 && rd.z < 0.0 && h.n.z > 0.5 && p.x > -DW && p.x < 0.0 && p.y < DH){ h.id = 9; }
  if (box(ro, rd, vec3(-DW - 0.075, 0.0, -0.01), vec3(-DW, DH + 0.075, 0.016), h.t, m)){ h.n = m; h.id = 4; }
  if (box(ro, rd, vec3(0.0, 0.0, -0.01), vec3(0.075, DH + 0.075, 0.016), h.t, m)){ h.n = m; h.id = 4; }
  if (box(ro, rd, vec3(-DW, DH, -0.01), vec3(0.0, DH + 0.075, 0.016), h.t, m)){ h.n = m; h.id = 4; }
  if (box(ro, rd, vec3(-1.75, 0.0, 0.0), vec3(-DW - 0.075, 0.10, 0.013), h.t, m)){ h.n = m; h.id = 4; }
  if (box(ro, rd, vec3(0.075, 0.0, 0.0), vec3(2.05, 0.10, 0.013), h.t, m)){ h.n = m; h.id = 4; }
  if (leaf(ro, rd, h.t, h.n, uv)){ h.id = 5; h.uv = uv; }
  { vec3 k = edge() + vec3(-0.065 * cos(door) - 0.05 * sin(door), 0.98, -0.065 * sin(door) + 0.05 * cos(door)); if (cap(ro, rd, k, k + vec3(-0.075 * cos(door), 0.0, -0.075 * sin(door)), 0.0095, h.t, h.n)) h.id = 10; vec3 j = k - vec3(-sin(door), 0.0, cos(door)) * 0.05; if (cap(ro, rd, j, k, 0.0095, h.t, h.n)) h.id = 10; }
  fixtures(ro, rd, h);
  if (duvet(ro, rd, h.t, h.n)) h.id = 6;
  return h;
}
bool blocked(vec3 ro, vec3 rd, float t){
  t -= 2e-3; vec3 m; vec2 uv; if (leaf(ro, rd, t, m, uv)) return true;
  Hit h; h.t = t; if (fixtures(ro, rd, h)) return true; return duvet(ro, rd, t, m);
}
// light arriving from the landing along rd, starting in the doorway
bool stand(vec3 ro, vec3 rd, inout float t, inout vec3 n){
  if (uMan.w < 0.5) return false; vec3 g = vec3(uMan.x, 0.0, -uMan.y); float l = uMan.z; bool h = false;
  h = cap(ro, rd, g + vec3(0.0, 0.50, 0.0), g + vec3(l * 0.6, 1.24, 0.0), 0.175, t, n) || h;
  h = cap(ro, rd, g + vec3(l * 0.9 - 0.11, 1.33, 0.0), g + vec3(l * 0.9 + 0.11, 1.33, 0.0), 0.075, t, n) || h;
  h = cap(ro, rd, g + vec3(l * 0.9, 1.42, 0.0), g + vec3(l * 0.9 + 0.02, 1.62, 0.02), 0.085, t, n) || h;
  h = cap(ro, rd, g + vec3(0.0, 0.06, 0.0), g + vec3(0.0, 0.5, 0.0), 0.09, t, n) || h;
  return h;
}
vec3 landing(vec3 ro, vec3 rd, bool direct){
  vec3 n = vec3(0, 0, 1), m; float t = 1e9; int id = 1; vec2 uv;
  vec3 a = vec3(-3.0, 0.0, -1.42), b = vec3(3.0, 2.5, -0.12);
  if (ro.z > -0.12 || true){                                          // the thickness of the wall
    if (box(ro, rd, vec3(-3.0, 0.0, -0.12), vec3(-DW, 2.5, -0.001), t, m)){ n = m; id = 4; }
    if (box(ro, rd, vec3(0.0, 0.0, -0.12), vec3(3.0, 2.5, -0.001), t, m)){ n = m; id = 4; }
    if (box(ro, rd, vec3(-DW, DH, -0.12), vec3(0.0, 2.5, -0.001), t, m)){ n = m; id = 4; }
  }
  if (rd.z < 0.0){ float q = (a.z - ro.z) / rd.z; if (q > 1e-4 && q < t){ t = q; n = vec3(0, 0, 1); id = 1; } }
  if (rd.y != 0.0){ float q = ((rd.y < 0.0 ? 0.0 : 2.5) - ro.y) / rd.y; if (q > 1e-4 && q < t){ t = q; n = vec3(0, -sign(rd.y), 0); id = rd.y < 0.0 ? 2 : 3; } }
  { float q = ((rd.x < 0.0 ? -3.0 : 3.0) - ro.x) / rd.x; if (q > 1e-4 && q < t){ t = q; n = vec3(-sign(rd.x), 0, 0); id = 1; } }
  if (leaf(ro, rd, t, m, uv)){ n = m; id = 5; }
  if (direct ? person(ro, rd, t, m) : stand(ro, rd, t, m)){ n = m; id = 11; }
  vec3 oc = ro - LAMP; float B = dot(oc, rd), C = dot(oc, oc) - LR * LR, D = B * B - C;
  if (D > 0.0){ float q = -B - sqrt(D); if (q > 1e-4 && q < t) return direct ? vec3(9.0, 6.2, 3.6) * 2.2 : vec3(9.0, 6.2, 3.6) * 2.2; }
  vec3 p = ro + rd * t, al = id == 11 ? vec3(0.10, 0.085, 0.08) : (id == 2 ? vec3(0.36, 0.23, 0.14) : (id == 5 || id == 4 ? vec3(0.74, 0.70, 0.64) : vec3(0.72, 0.64, 0.52)));
  if (id == 1 && n.z > 0.5){ vec2 f = p.xy - vec2(-0.14, 1.52); vec2 q = abs(f); if (q.x < 0.19 && q.y < 0.25) al = (q.x > 0.172 || q.y > 0.232) ? vec3(0.10, 0.07, 0.05) : ((q.x > 0.115 || q.y > 0.165) ? vec3(0.80, 0.77, 0.70) : vec3(0.16, 0.19, 0.22) + 0.25 * smoothstep(0.02, -0.03, f.y + 0.05 * sin(f.x * 19.0)) * vec3(0.3, 0.35, 0.2)); }
  if (dot(n, rd) > 0.0) n = -n;
  vec3 u = normalize(vec3(rnd() - 0.5, rnd() - 0.5, rnd() - 0.5) + 1e-4), l = LAMP + u * LR * 0.9 - p; float d2 = dot(l, l), d = sqrt(d2); l /= d;
  float c = max(dot(n, l), 0.0);
  if (c > 0.0){ float q = d - LR; if (stand(p + n * (id == 11 ? 0.12 : 2e-3), l, q, m) || leaf(p + n * 2e-3, l, q, m, uv)) c = 0.0; }
  float down = 0.35 + 0.65 * smoothstep(-0.2, 0.7, -l.y * -1.0);
  vec3 E = vec3(1.0, 0.70, 0.42) * 2.3 * c / max(d2, 0.02) + vec3(1.0, 0.66, 0.38) * 0.30;
  return al * E;
}
// one sample of the light coming in through the gap, for a surface point inside
vec3 gap(vec3 p, vec3 n, float part, float parts){            // the opening is split into parts from floor to top, so the samples spread evenly
  if (uLamp <= 0.0) return vec3(0.0);
  vec3 e = edge(); float w = length(e.xz), k = (part + rnd()) / parts, h = fract((part + rnd()) / parts + 0.5 / parts), pr; vec3 q, gn; float A;
  float a1 = w * DH, a2 = 0.5 * DW * DW * sin(door), a3 = DW * 0.009, s1 = a1 * 1.0, s2 = a2 * 0.8, s3 = a3 * 3.0, S = s1 + s2 + s3; if (S < 1e-6) return vec3(0.0);
  if (k * S < s1){ q = mix(vec3(0.0), e, rnd()); q.y = (parts > 1.5 ? h : rnd()) * DH; gn = normalize(vec3(-e.z, 0.0, e.x) + 1e-9); A = a1; pr = s1 / S; }
  else if (k * S < s1 + s2){ float a = sqrt(rnd()), b = rnd(); q = vec3(-DW, DH, 0.0) + a * ((1.0 - b) * vec3(DW, 0, 0) + b * (e + vec3(DW, 0, 0))); q.y = DH; gn = vec3(0, 1, 0); A = a2; pr = s2 / S; }
  else { q = mix(vec3(-DW, 0, 0), e, rnd()); q.y = rnd() * 0.009; gn = normalize(vec3(-(e.z), 0.0, e.x + DW)); A = a3; pr = s3 / S; }
  vec3 d = q - p; float d2 = dot(d, d), l = sqrt(d2); d /= l; float c = dot(n, d); if (c <= 0.0) return vec3(0.0);
  float cg = abs(dot(gn, d)); if (cg < 1e-3) return vec3(0.0);
  if (blocked(p + n * 2e-3, d, l)) return vec3(0.0);
  vec3 L = landing(q + d * 1e-3, d, false);
  return L * uLamp * c * cg * A / (d2 + 1e-3) / PI / pr;
}
vec3 night(vec3 p, vec3 n){                            // a window on the left, out of the picture
  if (uMoon <= 0.0) return vec3(0.0);
  vec3 q = vec3(-1.74, 0.95 + 1.15 * rnd(), 1.95 + 1.05 * rnd()), d = q - p; float d2 = dot(d, d), l = sqrt(d2); d /= l; float c = dot(n, d), cg = -d.x; if (c <= 0.0 || cg <= 0.0) return vec3(0.0);
  float mull = step(0.02, abs(q.z - 2.475)) * step(0.02, abs(q.y - 1.62));
  if (mull < 0.5 || blocked(p + n * 2e-3, d, l)) return vec3(0.0);
  return vec3(0.30, 0.46, 1.0) * uMoon * c * cg * 1.15 * 1.05 / (d2 + 1e-3) / PI;
}
vec3 clockglow(vec3 p, vec3 n){
  if (uGlow <= 0.0) return vec3(0.0);
  vec2 k = vec2(rnd(), rnd()) * 2.0 - 1.0; float c0 = cos(CA), s0 = sin(CA); vec3 a = vec3(k * CH, 0.001);
  vec3 q = CK + vec3(c0 * a.x - s0 * a.z, a.y, s0 * a.x + c0 * a.z), gn = vec3(-s0, 0.0, c0), d = q - p; float d2 = dot(d, d), l = sqrt(d2); d /= l;
  float c = dot(n, d), cg = -dot(gn, d); if (c <= 0.0 || cg <= 0.0) return vec3(0.0); Hit h; h.t = l - 3e-3; if (fixtures(p + n * 2e-3, d, h)) return vec3(0.0); vec3 m; float t = l - 3e-3; if (duvet(p + n * 2e-3, d, t, m)) return vec3(0.0);
  return textureLod(uFace, vec2(k.x * 0.5 + 0.5, 0.5 - k.y * 0.5), 4.0).rgb * uGlow * c * cg * CH.x * CH.y * 4.0 / (d2 + 2e-3) / PI;
}
float sticker(vec2 p){                                 // plastic stars on the ceiling
  float g = 0.0; vec2 c = floor(p / 0.36);
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++){ vec2 k = c + vec2(i, j); float s = k.x * 7.31 + k.y * 131.7; if (h1(s) > 0.60) continue;
    vec2 q = p - (k + 0.15 + 0.7 * vec2(h1(s + 1.0), h1(s + 2.0))) * 0.36; float a = atan(q.y, q.x) + 6.28 * h1(s + 3.0), R = mix(0.011, 0.028, pow(h1(s + 4.0), 2.0)), m = mod(a, 1.2566) - 0.6283;
    float r = length(q), e = R * 0.42 / max(cos(m) * 0.42 + abs(sin(m)) * 0.80, 0.05); g += (1.0 - smoothstep(e * 0.86, e, r)) * (0.5 + 0.9 * h1(s + 5.0)); }
  return g;
}
vec3 cosdir(vec3 n){ float a = 6.2831853 * rnd(), z = 2.0 * rnd() - 1.0, r = sqrt(max(1.0 - z * z, 0.0)); return normalize(n + vec3(r * cos(a), r * sin(a), z) * 0.999); }

void main(){
  uvec2 px = uvec2(gl_FragCoord.xy); st = px.x * 1973u ^ px.y * 9277u ^ uint(uPass) * 26699u ^ 0x9E3779B9u; rnd(); st ^= uint(uPass) * 2654435769u; rnd();
  door = mix(uDoor, uDoor1, rnd());
  vec2 s = (gl_FragCoord.xy + vec2(rnd(), rnd()) - 0.5) / uRes * 2.0 - 1.0; vec3 d = vec3(s.x * uRes.x / uRes.y * uTan, s.y * uTan, -1.0);
  float a = 6.2831853 * rnd(), r = sqrt(rnd()) * uLens; vec3 le = vec3(r * cos(a), r * sin(a), 0.0);
  vec3 ro = uEye + uAxes * le, rd = normalize(uAxes * (d * uFocus - le)), thr = vec3(1.0), col = vec3(0.0); bool first = true, gloss = true, seen = true;              // seen: this light still comes straight, or by reflection, to the eye
  for (int b = 0; b <= uBounces; b++){
    Hit h = room(ro, rd);
    if (h.id == 9){ if (gloss && uLamp > 0.0) col += thr * landing(ro + rd * h.t, rd, true) * uLamp; break; }
    vec3 p = ro + rd * h.t, n = h.n, al = vec3(0.5); if (dot(n, rd) > 0.0) n = -n;
    if (h.id == 1) al = vec3(0.50, 0.52, 0.55); else if (h.id == 3) al = vec3(0.68); else if (h.id == 4) al = vec3(0.70, 0.69, 0.66);
    else if (h.id == 2){ float w = floor(p.x / 0.13); float zz = p.z + 3.0 * h1(w * 3.1); al = vec3(0.34, 0.21, 0.125) * (0.72 + 0.5 * h1(w + floor(zz / 1.1) * 17.0)) * (0.82 + 0.3 * n2(vec2(p.x * 90.0, zz * 5.0))) * (1.0 - 0.6 * (1.0 - smoothstep(0.0, 0.0025, min(fract(p.x / 0.13) * 0.13, 0.13 - fract(p.x / 0.13) * 0.13)))); }
    else if (h.id == 5){ vec2 q = h.uv; al = vec3(0.66, 0.65, 0.62); vec2 e = vec2(min(abs(q.x - 0.12), abs(q.x - 0.68)), min(min(abs(q.y - 0.20), abs(q.y - 0.88)), min(abs(q.y - 1.10), abs(q.y - 1.88)))); bool in1 = q.x > 0.12 && q.x < 0.68 && ((q.y > 0.20 && q.y < 0.88) || (q.y > 1.10 && q.y < 1.88)); if (in1){ float m = min(e.x, e.y); al *= mix(0.55, 1.0, smoothstep(0.0, 0.018, m)); } }
    else if (h.id == 6) al = vec3(0.62, 0.64, 0.70); else if (h.id == 7) al = vec3(0.30, 0.19, 0.12) * (0.8 + 0.4 * n2(vec2(p.x * 9.0, p.z * 120.0))); else if (h.id == 8) al = vec3(0.035); else if (h.id == 10) al = vec3(0.55, 0.48, 0.36); else if (h.id == 13) al = vec3(0.40, 0.38, 0.36);
    if (h.id == 12){ if (gloss && uClock > 0.0) col += thr * textureLod(uFace, vec2(h.uv.x, 1.0 - h.uv.y), 0.0).rgb * uClock; al = vec3(0.02); }
    if (h.id == 3 && first && uStickers > 0.0) col += thr * vec3(0.55, 1.0, 0.62) * sticker(p.xz) * uStickers;
    first = false;
    float ks = h.id == 2 ? 0.55 : (h.id == 5 || h.id == 4 ? 0.35 : (h.id == 12 || h.id == 8 || h.id == 10 || h.id == 7 ? 0.7 : 0.0));     // varnish, paint, glass
    float fr = ks * (0.04 + 0.96 * pow(clamp(1.0 - dot(n, -rd), 0.0, 1.0), 5.0)); float pick = ks > 0.0 ? clamp(fr * 2.0, 0.08, 0.6) : 0.0;
    vec3 np = p + n * 2e-3;
    if (rnd() < pick){ thr *= fr / pick; vec3 m = reflect(rd, n); float ro_ = h.id == 2 ? 0.10 : (h.id == 12 ? 0.01 : 0.16); rd = normalize(m + ro_ * (vec3(rnd(), rnd(), rnd()) + vec3(rnd(), rnd(), rnd()) - 1.0)); if (dot(rd, n) <= 0.0) rd = m; ro = np; gloss = seen; }
    else { thr *= al * (1.0 - fr) / (1.0 - pick); { float N = b == 0 && uLamp > 0.0 ? 4.0 : 1.0, lim = (b == 0 ? 2.5 : 0.11) * max(uLamp, 0.02); vec3 g = vec3(0.0); for (float i = 0.0; i < N; i++){ vec3 c = gap(p, n, i, N); g += c * min(1.0, lim / max(max(c.x, max(c.y, c.z)), 1e-6)) / N; } vec3 c = night(p, n) + clockglow(p, n); g += c * min(1.0, lim / max(max(c.x, max(c.y, c.z)), 1e-6)); col += thr * g; } rd = cosdir(n); ro = np; gloss = seen = false; }
    if (b >= 2){ float q = clamp(max(thr.x, max(thr.y, thr.z)) * 1.4, 0.05, 1.0); if (rnd() > q) break; thr /= q; }
  }
  o = vec4(min(col, vec3(30.0)), 1.0);
}
