#version 430
// a rectangle in 1920x1080 page units
in vec2 in_p; out vec2 v_t; out vec2 v_q;
uniform vec4 uDst;   // x, y, w, h (y down)
uniform vec4 uSrc;   // u0, v0, u1, v1
void main(){
  vec2 q = in_p * 0.5 + 0.5; v_q = q;
  vec2 p = uDst.xy + q * uDst.zw;
  v_t = mix(uSrc.xy, uSrc.zw, q);
  gl_Position = vec4(p.x / 960.0 - 1.0, 1.0 - p.y / 540.0, 0.0, 1.0);
}
