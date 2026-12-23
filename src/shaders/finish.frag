#version 430
// exposure, glow, film response, vignette, grain
in vec2 v_uv; out vec4 o;
uniform sampler2D uTex, uBloom; uniform vec2 uRes;
uniform float uExposure, uBloomAmt, uGrain, uSeed, uVig, uScale, uFade;
uniform vec3 uTint;
uint hsh(uvec3 v){ v = v * 1664525U + 1013904223U; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16U; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return v.x ^ v.z; }
float rnd(uvec3 v){ return float(hsh(v)) / 4294967295.0; }
float gauss(uvec2 p, uint s){ return (rnd(uvec3(p, s)) + rnd(uvec3(p, s + 7U)) + rnd(uvec3(p, s + 19U)) + rnd(uvec3(p, s + 31U)) - 2.0) * 1.7; }
// Hable-free filmic curve: linear toe so black stays black, long soft shoulder, colours drift to white when very bright
vec3 film(vec3 x){
  float L = max(max(x.r, x.g), x.b);
  float l2 = dot(x, vec3(0.2126, 0.7152, 0.0722));
  float k = 1.0 - exp(-max(L - 0.6, 0.0) * 0.16);
  x = mix(x, vec3(l2 * 0.6 + L * 0.4), k * 0.85);
  vec3 a = x * (1.0 + x * 0.055) / (1.0 + x * 0.82);
  return clamp(a * 1.16, 0.0, 1.0);
}
void main(){
  vec2 p = v_uv * 0.5 + 0.5;
  vec3 c = texture(uTex, p).rgb, b = texture(uBloom, p).rgb;
  c = c * (1.0 - uBloomAmt * 0.5) + b * uBloomAmt * vec3(1.06, 1.0, 0.95);
  vec2 q = v_uv * vec2(1.0, uRes.y / uRes.x) ;
  c *= mix(1.0, 1.0 / pow(1.0 + dot(q, q) * 0.55, 2.0), uVig);
  c = film(max(c, 0.0) * uExposure * uTint) * uFade;
  c = mix(12.92 * c, 1.055 * pow(max(c, vec3(1e-7)), vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
  // grain is a fixed size on the 1080 page whatever the output size
  uvec2 gp = uvec2(gl_FragCoord.xy / max(uScale, 1.0)); uint sd = uint(uSeed);
  float lum = dot(c, vec3(0.3, 0.59, 0.11));
  float amp = uGrain * (0.35 + 1.0 * sqrt(clamp(lum, 0.0, 1.0)) * (1.0 - 0.65 * lum));
  float gr = gauss(gp, sd);
  c += (gr + 0.35 * vec3(gauss(gp, sd + 101U), gauss(gp, sd + 211U), gauss(gp, sd + 307U))) * amp;
  c += (rnd(uvec3(gl_FragCoord.xy, sd + 5U)) + rnd(uvec3(gl_FragCoord.xy, sd + 6U)) - 1.0) / 255.0;
  o = vec4(clamp(c, 0.0, 1.0), 1.0);
}
