#version 430
// every light is one instance: a soft capsule stretched along its own motion during the shutter
in vec3 i_p; in vec4 i_a; in vec2 i_b;       // position (sideways, up, year); temperature, strength, phase, kind
out vec2 v_q; flat out float v_len; flat out vec3 v_col; flat out float v_sig; flat out float v_flat;
uniform mat4 uV0, uV1;          // world to camera at shutter open and close
uniform float uFocal;           // pixels
uniform vec2 uRes, uJit;
uniform float uYear, uAhead, uTime, uWall, uFall, uKnee, uGain, uFocus, uAper, uStars, uHazeD, uPool, uMinSig, uSnow, uWallGain, uTube;
const float YINF = 2026.87;
vec3 glow(float T){
  T = clamp(T, 1000.0, 20000.0) / 100.0; vec3 c;
  c.r = T <= 66.0 ? 1.0 : clamp(1.2929 * pow(T - 60.0, -0.1332), 0.0, 1.0);
  c.g = T <= 66.0 ? clamp(0.39008 * log(T) - 0.63184, 0.0, 1.0) : clamp(1.1299 * pow(T - 60.0, -0.0755), 0.0, 1.0);
  c.b = T >= 66.0 ? 1.0 : (T <= 19.0 ? 0.0 : clamp(0.54321 * log(T - 10.0) - 1.19625, 0.0, 1.0));
  c = pow(c, vec3(2.2)); return c / max(dot(c, vec3(0.2126, 0.7152, 0.0722)), 0.1);
}
vec2 px(vec3 c){ return c.xy / -c.z * uFocal; }
void main(){
  vec2 corner = vec2((gl_VertexID & 1) * 2 - 1, (gl_VertexID >> 1) * 2 - 1);
  float kind = i_a.w, on = 1.0; vec3 P = i_p; float I = i_a.y;
  v_flat = 0.0;
  if (kind < 0.5){                                                   // people, one light per million per generation
    on = 1.0 - smoothstep(uYear + uAhead * 0.45, uYear + uAhead, P.z + 60.0 * (i_a.z - 0.5));
    float fire = 1.0 - smoothstep(1780.0, 1900.0, P.z);
    on *= 1.0 - fire * 0.42 * (0.5 + 0.5 * sin(uTime * (5.0 + 7.0 * i_a.z) + i_a.z * 90.0)) * (0.5 + 0.5 * sin(uTime * 3.1 + i_a.z * 40.0));
  } else if (kind < 1.5){                                            // the curve carried on past 1960
    on = smoothstep(uWall, uWall * 0.80 - 30.0, P.y - 56.0 + 0.10 * uWall * (i_a.z - 0.5)) * step(0.001, uWall);
    float cl = uTube * smoothstep(110.0, 760.0, P.y); cl *= cl * (3.0 - 2.0 * cl) * 0.5 + 0.5;
    vec2 seat = vec2(sin(i_b.x) * i_b.y, P.z - 44.0 + cos(i_b.x) * i_b.y); float far = length(seat - P.xz), tr = smoothstep(0.0, 0.25, cl) * (1.0 - smoothstep(0.80, 1.0, cl));
    I = mix(I, min(I, 0.60) * (1.0 - 0.75 * smoothstep(60.0, 320.0, far)), tr);           // lines that have a long way to go stay quiet until they get there
    P.xz = mix(P.xz, seat, cl);                                                          // the wall closes into a tube
    float t = max(uFall - i_a.z * 2.3 - 0.0011 * (P.y - 56.0), 0.0);          // later it comes down like snow
    P.y -= 11.0 * t + 10.0 * t * t; P.x += 9.0 * sin(t * 1.3 + i_a.z * 50.0) * min(t, 1.0); P.z -= 26.0 * t * i_a.z;
    on *= mix(1.0, smoothstep(uKnee - 4.0, uKnee + 40.0, P.y), step(0.001, uFall)) * (1.0 - smoothstep(1.7, 4.2, t));
    I *= mix(1.0, 0.75, step(0.001, t));
  } else if (kind < 2.5){ on = uStars * smoothstep(3.0, 70.0, P.y) * (0.8 + 0.2 * sin(uTime * (3.0 + 5.0 * i_a.z) + i_a.z * 80.0)); }                             // stars
  else { on = smoothstep(1960.0, 1961.0, P.z) * uSnow; }             // what really came after 1960
  vec4 a, b;
  if (kind > 1.5 && kind < 2.5){ a = vec4(mat3(uV0) * P, 1.0); b = vec4(mat3(uV1) * P, 1.0); }
  else { a = uV0 * vec4(P, 1.0); b = uV1 * vec4(P, 1.0); }
  if (on < 0.002 || a.z > -1.0 || b.z > -1.0){ gl_Position = vec4(2.0, 2.0, 2.0, 1.0); return; }
  float D = 0.5 * (length(a.xyz) + length(b.xyz));
  vec2 p0 = px(a.xyz), p1 = px(b.xyz);
  float sig, F, S = uRes.y / 1080.0;
  if (kind > 1.5 && kind < 2.5){ sig = 0.75 * S; F = I * 5.0 * S * S; }
  else {
    float coc = uAper * abs(1.0 / D - 1.0 / uFocus) * uFocal;
    sig = sqrt(uMinSig * uMinSig * S * S + pow(0.42 * uFocal / D, 2.0) + coc * coc * 0.18);
    F = I * uGain * S * S * 2.6e4 / pow(D * D + 900.0, 0.72) * exp(-D / uHazeD);
    if (kind > 0.5 && kind < 1.5) F *= uWallGain * pow(20000.0 / (D * D + 900.0), 0.28);
    v_flat = smoothstep(2.2 * S, 7.0 * S, coc);
  }
  vec2 d = p1 - p0; float L = length(d); vec2 u = L > 1e-3 ? d / L : vec2(1.0, 0.0), n = vec2(-u.y, u.x);
  if (uPool > 0.5){                                                  // soft light on the ground around it
    float hgt = max(uV0[3].w * 0.0 + 1.0, 1.0);
    vec4 g = uV0 * vec4(P + vec3(0.0, 0.0, 9.0), 1.0); float sy = clamp(abs(px(g.xyz).y - p0.y), 0.4 * S, 400.0 * S), sx = 9.0 * uFocal / D;
    if (kind > 0.5) { gl_Position = vec4(2.0); return; }
    vec2 q = 0.5 * (p0 + p1) + corner * vec2(sx, sy) * 2.6;
    v_q = corner * 2.6; v_len = 0.0; v_sig = 1.0; v_flat = 0.0;
    v_col = glow(i_a.x) * F * on * uPool * 0.05 * exp(-D / 260.0) / (6.2832 * sx * sy);
    gl_Position = vec4((q + uJit) / (uRes * 0.5), 0.0, 1.0); return;
  }
  float R = sig * 3.2;
  vec2 q = 0.5 * (p0 + p1) + u * corner.x * (L * 0.5 + R) + n * corner.y * R;
  v_q = vec2(corner.x * (L * 0.5 + R), corner.y * R); v_len = L * 0.5; v_sig = sig;
  v_col = glow(i_a.x) * F * on / (6.2832 * sig * sig + L * sig * 2.5066);
  gl_Position = vec4((q + uJit) / (uRes * 0.5), 0.0, 1.0);
}
