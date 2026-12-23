#version 430
in vec2 v_uv; out vec4 o; uniform sampler2D uTex; uniform int uFirst;
vec3 s(vec2 p){ return max(texture(uTex, p).rgb, vec3(0.0)); }
void main(){
  vec2 t = 1.0 / vec2(textureSize(uTex, 0)), p = v_uv * 0.5 + 0.5;
  vec3 A = s(p + t * vec2(-2, -2)), B = s(p + t * vec2(0, -2)), C = s(p + t * vec2(2, -2));
  vec3 D = s(p + t * vec2(-2, 0)),  E = s(p),                    F = s(p + t * vec2(2, 0));
  vec3 G = s(p + t * vec2(-2, 2)),  H = s(p + t * vec2(0, 2)),   I = s(p + t * vec2(2, 2));
  vec3 J = s(p + t * vec2(-1, -1)), K = s(p + t * vec2(1, -1)),  L = s(p + t * vec2(-1, 1)), M = s(p + t * vec2(1, 1));
  o = vec4(E * 0.125 + (A + C + G + I) * 0.03125 + (B + D + F + H) * 0.0625 + (J + K + L + M) * 0.125, 1.0);
}
