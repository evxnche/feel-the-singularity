#version 430
// A Schwarzschild black hole (units: M = 1) seen by a camera with any position, direction and
// velocity, inside or outside the horizon. The disk around it is made of lines of writing.
//
// Light is traced backwards. The camera's view is first turned into the frame of an observer
// falling freely from rest far away (that frame is well behaved at the horizon), then each ray
// obeys u'' = 3u^2 - u, with u = 1/r and the angle around the hole as the parameter.
in vec2 v_uv; out vec4 o;

uniform vec2  uRes, uJit;
uniform float uSeed;
uniform float uTan0, uTan1;            // tan(half vertical field of view), shutter open / close
uniform vec3  uP0, uP1;                // camera position
uniform mat3  uR0, uR1;                // camera axes as columns: right, up, back
uniform vec3  uV0, uV1;                // camera velocity relative to the free-fall frame
uniform float uTau0, uTau1;            // how far the disk has turned
uniform float uT0, uT1;                // seconds since the pull-back began, drives the typing
uniform sampler2D uAtlas, uPage, uReveal, uAround, uReveal2;
uniform float uRIn, uROut, uR0ring, uPitch;   // disk edges, the prompt's ring, spacing of the lines
uniform float uSpread;                 // how many rows from the prompt are switched on
uniform float uDisk, uSky, uHaze, uCursor, uStream;
uniform float uShiftPow;               // strength of the doppler brightening
uniform float uTextGain, uBlack, uAdapt, uSolid, uBlink, uPlain, uReply, uEdge;

const float PI = 3.14159265358979;

float hash1(uint n){ n = (n << 13U) ^ n; n = n * (n * n * 15731U + 789221U) + 1376312589U; return float(n & 0x7fffffffU) / 2147483647.0; }
float hash2(ivec2 p){ return hash1(uint(p.x) * 1597334677U ^ uint(p.y) * 3812015801U); }
float hash3(ivec3 p){ return hash1(uint(p.x) * 1597334677U ^ uint(p.y) * 3812015801U ^ uint(p.z) * 2654435769U); }

// colour of a glowing body at temperature T (kelvin), luminance about 1
vec3 glow(float T){
  T = clamp(T, 900.0, 30000.0) / 100.0; vec3 c;
  c.r = T <= 66.0 ? 1.0 : clamp(1.2929 * pow(T - 60.0, -0.1332), 0.0, 1.0);
  c.g = T <= 66.0 ? clamp(0.39008 * log(T) - 0.63184, 0.0, 1.0) : clamp(1.1299 * pow(T - 60.0, -0.0755), 0.0, 1.0);
  c.b = T >= 66.0 ? 1.0 : (T <= 19.0 ? 0.0 : clamp(0.54321 * log(T - 10.0) - 1.19625, 0.0, 1.0));
  c = pow(c, vec3(2.2));
  return c / max(dot(c, vec3(0.2126, 0.7152, 0.0722)), 0.08);
}

vec2 f(vec2 y){ return vec2(y.y, 3.0 * y.x * y.x - y.x); }
vec2 rk4(vec2 y, float h){
  vec2 a = f(y), b = f(y + 0.5 * h * a), c = f(y + 0.5 * h * b), d = f(y + h * c);
  return y + h / 6.0 * (a + 2.0 * b + 2.0 * c + d);
}

float vnoise1(float x, float s){ float i = floor(x), t = x - i; t = t * t * (3.0 - 2.0 * t);
  return mix(hash2(ivec2(int(i), int(s))), hash2(ivec2(int(i) + 1, int(s))), t); }
float vnoise2(vec2 x, int s){ vec2 i = floor(x), t = x - i; t = t * t * (3.0 - 2.0 * t); ivec2 k = ivec2(i);
  return mix(mix(hash3(ivec3(k, s)), hash3(ivec3(k + ivec2(1, 0), s)), t.x),
             mix(hash3(ivec3(k + ivec2(0, 1), s)), hash3(ivec3(k + ivec2(1, 1), s)), t.x), t.y); }

float boxcov(float x, float a, float b, float w){ w = max(w, 1e-4); return (clamp(x + 0.5 * w, a, b) - clamp(x - 0.5 * w, a, b)) / w; }

// ------------------------------------------------------------------ the writing
struct Ink { float person, machine, cursor, wide, line; };

Ink writing(float r, float az, vec4 dr_daz, float tau, float T){
  float px = uPitch / 128.0;                         // size of one page pixel
  float Y  = (r - uR0ring) / px + 4160.0;            // row coordinate, in page pixels
  float row = floor(Y / 128.0);
  float rr = uR0ring + (row - 32.0) * uPitch;
  float spin = tau * pow(rr, -1.5) - pow(uR0ring, -1.5) * 25.0 * (1.0 - exp(-tau / 25.0));   // the camera follows the prompt's ring at first
  float a = az + spin;
  a = a - 2.0 * PI * floor((a + PI) / (2.0 * PI));
  float X = 4096.0 + a * rr / px;
  vec2 gx = vec2(dr_daz.z * rr, dr_daz.x) / px, gy = vec2(dr_daz.w * rr, dr_daz.y) / px;   // d(X,Y)/dx, /dy
  float fwX = max(abs(gx.x) + abs(gy.x), 1e-3), fwY = max(abs(gx.y) + abs(gy.y), 1e-3);
  Ink k = Ink(0.0, 0.0, 0.0, smoothstep(24.0, 500.0, fwY), 1.0);
  float hl = hash2(ivec2(int(row), 21)); k.line = mix(1.0, 0.35 + 1.9 * hl * hl, smoothstep(6.0, 40.0, fwY));

  float on = 1.0 - smoothstep(uSpread * 0.55, uSpread, abs(row - 32.0) + abs(X - 4096.0) / 850.0);
  if (row == 32.0 && abs(X - 4096.0) < 860.0) on = 1.0;
  if (on <= 0.0) return k;

  // the page around the prompt, then the same kind of page repeating outwards
  float L0 = 3296.0 - 100.0 - 2100.0;
  bool mainp = X > L0 && X < L0 + 6300.0 && row >= 0.0 && row < 64.0;
  float h1 = hash2(ivec2(int(row), 11)), h2 = hash2(ivec2(int(row), 12)), h3 = hash2(ivec2(int(row), 13));
  float age = r + (h3 - 0.5) * 0.9 * smoothstep(0.8, 1.6, abs(r - uR0ring));
  if (mainp || (age >= 6.3 && age < 9.3)){
    vec2 t; vec4 rv, bk; float TT = T, ahead = 0.0, yy = fract(Y / 128.0);
    if (mainp){
      t = textureGrad(uPage, vec2(X, Y) / 8192.0, gx / 8192.0, gy / 8192.0).rg;
      rv = texelFetch(uReveal, ivec2(int(X * 0.25), int(row)), 0);
      bk = texelFetch(uReveal, ivec2(max(int(X * 0.25 - 2.4), 0), int(row)), 0);      // the cursor stands a little clear of the last letter
      ahead = step(texelFetch(uReveal, ivec2(max(int(X * 0.25 - 1.25), 0), int(row)), 0).r, TT);
    } else {
      float col = floor((X - L0) / 2100.0);
      ivec2 cell = ivec2(int(floor(col / 4.0)), int(floor(row / 64.0)));
      float sc = floor(hash3(ivec3(cell, 3)) * 4.0), sr = floor(hash3(ivec3(int(col), cell.y, 4)) * 64.0);
      vec2 q = vec2(mod(X - L0 + sc * 2100.0, 8400.0), mod(row + sr, 64.0) * 128.0 + yy * 128.0);
      t = textureGrad(uAround, q / vec2(8400.0, 8192.0), gx / vec2(8400.0, 8192.0), gy / vec2(8400.0, 8192.0)).rg;
      rv = texelFetch(uReveal2, ivec2(int(q.x * 0.25), int(q.y / 128.0)), 0);
      bk = texelFetch(uReveal2, ivec2(max(int(q.x * 0.25) - 3, 0), int(q.y / 128.0)), 0);
      TT = T - 2.0 + 6.0 * hash3(ivec3(cell, 9));
    }
    float vis = step(rv.r, TT);
    float cur = step(rv.b, TT) * step(TT, rv.g) * (1.0 - max(vis, ahead)) * step(bk.r, TT) * boxcov(yy, 0.2, 0.8, fwY / 128.0);
    if (rv.a > 0.5) cur *= uBlink;      // the person's own cursor blinks
    if (mainp && row == 32.0 && X - 4096.0 > uEdge) vis = 0.0;     // letters come out from behind the cursor
    float even = mix(1.0, 1.75, k.wide);                     // the page has more empty space than the strips
    k.person = t.r * vis * on * even; k.machine = t.g * vis * on * even; k.cursor = cur * on;
    return k;
  }
  // everything else: long strips, chosen by age. inner rings are new, outer rings are old.
  float lo, n;
  if (age < 6.3)       { lo = 0.0;   n = 20.0; }
  else if (age < 9.3)  { lo = 20.0;  n = 48.0; }
  else if (age < 10.6) { lo = 68.0;  n = 14.0; }
  else if (age < 12.2) { lo = 82.0;  n = 16.0; }
  else if (age < 14.0) { lo = 98.0;  n = 12.0; }
  else                 { lo = 110.0; n = 18.0; }
  float ar = lo + floor(h1 * n);
  float yy = fract(Y / 128.0);
  float ax = X * 0.5 + h2 * 8192.0;
  vec2 uv = vec2(ax, (ar + clamp(yy, 0.02, 0.98)) * 64.0) / 8192.0;
  vec2 t = textureGrad(uAtlas, uv, gx * 0.5 / 8192.0, gy * 0.5 / 8192.0).rg;
  // writing heads travel along the line, laying down new text over old
  float Lc = mix(1500.0, 5200.0, h3), sp = mix(500.0, 1500.0, h1) * uStream;
  float w = fract((X * 0.5 - sp * T) / Lc + h2);
  float fw = fwX * 0.5 / Lc, gap = mix(0.03, 0.17, h2);
  float dark = boxcov(w, 0.0, gap, fw);
  float bar = boxcov(w, 0.0, 9.0 / Lc, fw) * boxcov(yy, 0.14, 0.86, fwY / 128.0);
  k.person = t.r * (1.0 - dark) * on; k.machine = t.g * (1.0 - dark) * on; k.cursor = bar * on;
  return k;
}

// ------------------------------------------------------------------ the disk
vec4 disk(float r, vec3 P, float E, float Lz, vec4 dr_daz, float tau, float T){
  float edge = smoothstep(uRIn, uRIn + 0.9, r) * (1.0 - smoothstep(uROut - 3.5, uROut, r));
  if (edge <= 0.0) return vec4(0.0);
  float az = atan(P.x, -P.y);
  Ink k = writing(r, az, dr_daz, tau, T);

  float Om = -pow(r, -1.5), ut = 1.0 / sqrt(max(1.0 - 3.0 / r, 0.08));
  float g = 1.0 / max(ut * (E - Om * Lz), 1e-3);                 // frequency seen / frequency sent
  float x = r / uRIn;
  float T0 = 6900.0 * pow(x, -1.02);                             // old writing is firelight, new writing is a screen
  float prof = pow(x, -1.15);

  // grooves and drifting clumps, only where single lines can no longer be told apart
  float n1 = vnoise1(r * 2.3, 1.0), n2 = vnoise1(r * 9.0, 2.0), n3 = vnoise1(r * 37.0, 3.0), n4 = vnoise1(r * 95.0, 4.0);
  float groove = (0.55 + 0.9 * n1) * (0.55 + 0.9 * n2) * (0.6 + 0.8 * n3) * (0.7 + 0.6 * n4);
  float c = 0.0;
  for (int i = 0; i < 2; i++){                                   // two crossfading copies so shear never winds up
    float ph = fract(tau / 60.0 + 0.5 * float(i)), wt = 1.0 - abs(2.0 * ph - 1.0);
    float aa = az + (ph - 0.5) * 60.0 * pow(r, -1.5);
    vec2 q = vec2(cos(aa), sin(aa));
    c += wt * (0.55 * vnoise2(vec2(r * 1.7, 0.0) + q * 5.0 + 40.0, 5 + i) + 0.3 * vnoise2(vec2(r * 4.0, 0.0) + q * 13.0 + 80.0, 7 + i)
             + 0.15 * vnoise2(vec2(r * 9.0, 0.0) + q * 31.0 + 160.0, 9 + i));
  }
  float clump = 0.35 + 1.55 * smoothstep(0.22, 0.80, c);
  float shade = mix(1.0, groove * clump, k.wide * 0.92 + 0.08);

  float bright = prof * shade * edge * pow(g, uShiftPow) * k.line * mix(1.0, uAdapt, smoothstep(8.0, 200.0, max(length(dr_daz.xy) / uPitch * 128.0, 1e-3)));
  float near = 1.0 - smoothstep(3.0, 26.0, max(length(dr_daz.xy) / uPitch * 128.0, 1e-3));
  vec3 warm = glow(clamp(T0 * mix(0.62, 0.90, near) * g, 1100.0, 6600.0)), cool = glow(clamp(T0 * 1.5 * g, 2600.0, 16000.0));
  warm = mix(warm, vec3(0.86, 0.86, 0.87), uPlain);
  vec3 e = (k.person * warm + k.machine * cool * uReply) * uTextGain;
  e += k.cursor * glow(9500.0 * g) * uCursor;
  float cov = clamp(k.person + k.machine + k.cursor, 0.0, 1.0);
  float haze = uHaze * k.wide;
  e += haze * mix(warm, cool, 0.45);
  float alpha = clamp(max(cov * 1.2, uSolid * edge * mix(1.0, 0.62 + 0.38 * min(shade, 1.0), k.wide)), 0.0, 1.0) * uDisk;
  return vec4(e * bright * uDisk, alpha);
}

// ------------------------------------------------------------------ the sky
vec3 stars(vec3 d, vec3 dx, vec3 dy, float g){
  vec3 a = abs(d); int face; vec2 q; float m; mat2 J;               // J: how the sky moves from one pixel to the next
  if (a.x > a.y && a.x > a.z){ face = d.x > 0.0 ? 0 : 1; m = a.x; q = d.yz / m; float s = sign(d.x); J = mat2((dx.yz - q * s * dx.x) / m, (dy.yz - q * s * dy.x) / m); }
  else if (a.y > a.z){ face = d.y > 0.0 ? 2 : 3; m = a.y; q = d.zx / m; float s = sign(d.y); J = mat2((dx.zx - q * s * dx.y) / m, (dy.zx - q * s * dy.y) / m); }
  else { face = d.z > 0.0 ? 4 : 5; m = a.z; q = d.xy / m; float s = sign(d.z); J = mat2((dx.xy - q * s * dx.z) / m, (dy.xy - q * s * dy.z) / m); }
  float dt = determinant(J), area = max(abs(dt), 1e-12); mat2 I = inverse(abs(dt) < 1e-12 ? J + mat2(1e-6, 0.0, 0.0, 1e-6) : J);
  float px = uRes.y / 1080.0, sg = 0.72 * px, reach = max(length(J[0]), length(J[1])) * 2.5 * px;
  vec3 sum = vec3(0.0);
  for (int L = 0; L < 3; L++){
    float n = L == 0 ? 26.0 : (L == 1 ? 90.0 : 260.0);
    float F = L == 0 ? 2.6e-5 : (L == 1 ? 4.2e-6 : 7.0e-7);
    vec2 c = (q * 0.5 + 0.5) * n; ivec2 ic = ivec2(floor(c));
    float fine = smoothstep(0.7, 1.6, reach * n);                    // too fine to separate: turns into average light
    sum += fine * vec3(0.95, 0.97, 1.05) * F * 0.05 * n * n / 4.0 * pow(m, 3.0); if (fine >= 1.0) continue;
    for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++){
      ivec2 cc = ic + ivec2(i, j); if (cc.x < 0 || cc.y < 0 || cc.x >= int(n) || cc.y >= int(n)) continue;
      int s = face * 7 + L * 50;
      float h = hash3(ivec3(cc, s)); if (h > (L == 0 ? 0.20 : (L == 1 ? 0.12 : 0.07))) continue;
      vec2 off = vec2(hash3(ivec3(cc, s + 1)), hash3(ivec3(cc, s + 2)));
      vec2 e = I * ((vec2(cc) + off) / n * 2.0 - 1.0 - q);           // distance in pixels, so stars stay round however the sky is bent
      float mag = pow(hash3(ivec3(cc, s + 3)), 4.0) * 3.2 + 0.12;
      float tk = mix(3600.0, 13000.0, pow(hash3(ivec3(cc, s + 4)), 1.4));
      sum += glow(tk * g) * F * mag * exp(-dot(e, e) / (2.0 * sg * sg)) / (6.2832 * sg * sg) * min(1.0 / (area * pow(m, 3.0)), 6e6) * (1.0 - fine);
    }
  }
  return sum;
}

void main(){
  uvec2 pix = uvec2(gl_FragCoord.xy);
  float tj = fract(hash1(pix.x * 1973U ^ pix.y * 9277U) + uSeed);   // each pixel samples its own moment in the shutter
  vec3 p = mix(uP0, uP1, tj);
  mat3 R3 = mat3(normalize(mix(uR0[0], uR1[0], tj)), normalize(mix(uR0[1], uR1[1], tj)), normalize(mix(uR0[2], uR1[2], tj)));
  float tn = mix(uTan0, uTan1, tj), tau = mix(uTau0, uTau1, tj), T = mix(uT0, uT1, tj);
  vec3 be = mix(uV0, uV1, tj);
  vec2 s = (gl_FragCoord.xy + uJit) / uRes * 2.0 - 1.0;
  vec3 nc = normalize(R3 * vec3(s.x * uRes.x / uRes.y * tn, s.y * tn, -1.0));

  // camera frame -> free-fall frame. the photon moves along -nc with unit energy.
  float ga = 1.0 / sqrt(max(1.0 - dot(be, be), 1e-6)), bq = -dot(be, nc);
  float w = ga * (1.0 + bq);
  vec3 n = -(-nc + be * (ga * ga / (ga + 1.0) * bq + ga)) / w;

  float rc = length(p); vec3 R = p / rc;
  float v = sqrt(2.0 / rc), nr = dot(n, R);
  vec3 tv = n - nr * R; float nt = max(length(tv), 1e-6); tv /= nt;
  float E = w * (1.0 + v * nr);                                    // energy far away
  float Lz = -w * rc * (R.x * n.y - R.y * n.x);

  vec3 col = vec3(0.0); float trans = 1.0;
  bool alive = E > 1e-5;
  vec2 y = vec2(1.0 / rc, -(nr + v) / (nt * rc));
  float phi = 0.0, pc = atan(-R.z, tv.z); if (pc <= 0.0) pc += PI;
  float r1 = 0.0, a1 = 0.0; bool hit[3]; float hr[3]; vec3 hP[3]; float ha[3];
  for (int k = 0; k < 3; k++){ hit[k] = false; hr[k] = 0.0; ha[k] = 0.0; hP[k] = vec3(1.0, 0.0, 0.0); }
  bool escaped = false; float pe = 0.0; int k = 0;

  for (int i = 0; i < 260 && alive; i++){
    float h = 0.055;
    if (y.y > 0.0) h = min(h, 0.22 * max(y.x, 0.03) / y.y + 0.002);
    else if (y.x > 0.3) h = min(h, 0.16 * y.x / max(-y.y, 1e-6));       // deep inside, light climbs out in very small turns
    bool cross = false;
    if (k < 3 && phi + h >= pc){ h = pc - phi; cross = true; }
    if (y.y < 0.0 && y.x < 0.05){                                   // nearly free space: jump straight to infinity
      float se = atan(y.x, -y.y);
      if (se <= h || (k >= 3 && y.x < 0.02)){ escaped = true; pe = phi + se; break; }
    }
    y = rk4(y, h); phi += h;
    if (y.x <= 0.0){ escaped = true; pe = phi; break; }
    if (y.x > 0.5 && y.y > 0.0) break;                              // swallowed
    if (cross){
      hr[k] = 1.0 / y.x; hP[k] = cos(phi) * R + sin(phi) * tv; ha[k] = atan(hP[k].x, -hP[k].y);
      hit[k] = hr[k] > uRIn && hr[k] < uROut;
      k++; pc += PI;
    }
    if (phi > 11.0) break;
  }
  // derivatives are taken outside the branches so neighbouring pixels agree
  for (int j = 0; j < 3; j++){
    vec4 dd = vec4(dFdx(hr[j]), dFdy(hr[j]), dFdx(ha[j]), dFdy(ha[j]));
    dd.zw -= 2.0 * PI * round(dd.zw / (2.0 * PI));
    float cap = 1.6; dd = clamp(dd, -cap, cap);
    if (hit[j] && trans > 0.004){
      vec4 c = disk(hr[j], hP[j], E, Lz, dd, tau, T);
      col += trans * c.rgb; trans *= 1.0 - c.a;
    }
  }
  vec3 dir = escaped ? normalize(cos(pe) * R + sin(pe) * tv) : vec3(0.0, 0.0, 1.0);
  vec3 ddx = dFdx(dir), ddy = dFdy(dir);
  if (escaped && uSky > 0.0){
    float g = 1.0 / max(E, 1e-4);
    col += trans * uSky * stars(dir, ddx, ddy, g) * pow(min(g, 40.0), 3.0);
  }
  o = vec4(min(col, vec3(400.0)) * (1.0 - uBlack), 1.0);
}
