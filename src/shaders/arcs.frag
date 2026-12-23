#version 430
in vec3 v_c; in float v_y; out vec4 o;
void main(){ o = vec4(v_c * exp(-3.0 * v_y * v_y), 0.0); }
