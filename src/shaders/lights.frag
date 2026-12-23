#version 430
in vec2 v_q; flat in float v_len; flat in vec3 v_col; flat in float v_sig; flat in float v_flat; out vec4 o;
void main(){
  float dx = max(abs(v_q.x) - v_len, 0.0); float d = length(vec2(dx, v_q.y)) / v_sig;
  float g = exp(-0.5 * d * d), disc = (1.0 - smoothstep(1.62, 1.86, d)) * 0.62 * (0.8 + 0.35 * smoothstep(0.6, 1.7, d));
  o = vec4(v_col * mix(g, disc, v_flat), 0.0);
}
