#version 430
// one thread of talk between two lights: a low arc, drawn as a ribbon of 24 pieces
in vec3 i_a, i_b; in vec2 i_r; out vec3 v_c; out float v_y;
uniform mat4 uV0, uV1; uniform float uFocal, uMid, uTime, uAmt; uniform vec2 uRes, uJit;
vec3 at(float t){ float L = length(i_b - i_a); vec3 p = mix(i_a, i_b, t); p.y += 4.0 * t * (1.0 - t) * min(0.22 * L, 26.0) * (0.6 + 0.8 * i_r.y); return p; }
vec4 cam(vec3 p){ return mix(uV0 * vec4(p, 1.0), uV1 * vec4(p, 1.0), uMid); }
void main(){
  int k = gl_VertexID / 2; float side = float((gl_VertexID & 1) * 2 - 1), t = float(k) / 24.0;
  vec4 a = cam(at(t)), b = cam(at(min(t + 0.02, 1.0))), c = cam(at(max(t - 0.02, 0.0))); float S = uRes.y / 1080.0;
  if (a.z > -6.0 || b.z > -6.0 || c.z > -6.0){ gl_Position = vec4(uintBitsToFloat(0x7fc00000u)); v_c = vec3(0.0); v_y = 0.0; return; }     // behind the camera: not a number, so the piece is dropped whole
  vec2 p = a.xy / -a.z * uFocal, d = normalize(b.xy / -b.z - c.xy / -c.z + 1e-6), n = vec2(-d.y, d.x); float w = max(1.7 * S, 1.6);
  gl_Position = vec4((p + n * side * w + uJit) / (uRes * 0.5), 0.0, 1.0); v_y = side;
  float born = i_r.x * 0.85, on = smoothstep(born, born + 0.15, uAmt);                       // they switch on one by one
  float grow = smoothstep(born, born + 0.12, uAmt); if (t > grow) on = 0.0;
  float ph = fract(uTime * (0.32 + 0.4 * i_r.y) + i_r.x * 17.0), q = abs(t - ph * 1.3 + 0.15); float pulse = exp(-q * q * 700.0);
  float I = (0.075 + 3.6 * pulse) * on * S * 1.7 / w * 46.0 / (30.0 + -a.z * 0.55);
  v_c = mix(vec3(1.0, 0.62, 0.30), vec3(0.72, 0.86, 1.0), i_r.y) * I * exp(a.z / 420.0);
}
