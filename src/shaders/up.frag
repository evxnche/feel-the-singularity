#version 430
in vec2 v_uv; out vec4 o; uniform sampler2D uLow, uHigh; uniform float uMix;
void main(){
  vec2 p = v_uv * 0.5 + 0.5, t = 1.0 / vec2(textureSize(uLow, 0)); vec3 c = vec3(0.0);
  float w[3] = float[](1.0, 2.0, 1.0);
  for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) c += texture(uLow, p + t * vec2(i, j)).rgb * w[i + 1] * w[j + 1];
  o = vec4(mix(texture(uHigh, p).rgb, c / 16.0, uMix), 1.0);
}
