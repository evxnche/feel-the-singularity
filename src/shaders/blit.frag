#version 430
in vec2 v_t; in vec2 v_q; out vec4 o;
uniform sampler2D uTex; uniform vec3 uCol; uniform float uSoft; uniform int uSolid;
void main(){
  if (uSolid == 1){ o = vec4(uCol, 0.0); return; }
  vec2 dx = dFdx(v_t), dy = dFdy(v_t); float a = 0.0;
  int N = 4; float sp = 1.0 + uSoft;
  for (int j = 0; j < N; j++) for (int i = 0; i < N; i++){
    vec2 k = (vec2(i, j) + 0.5) / float(N) - 0.5;
    a += texture(uTex, v_t + (dx * k.x + dy * k.y) * sp).r;
  }
  o = vec4(uCol * a / float(N * N), 0.0);
}
