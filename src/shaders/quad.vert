#version 430
in vec2 in_p; out vec2 v_uv;
void main(){ v_uv = in_p; gl_Position = vec4(in_p, 0.0, 1.0); }
