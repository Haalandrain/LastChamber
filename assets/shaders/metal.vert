#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
uniform mat4 shadowVP;
in vec4 p3d_Vertex;
in vec4 p3d_Color;
in vec3 p3d_Normal;
out vec3 world, localPos, normal;
out vec4 paint, shadowCoord;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    vec4 pos = p3d_ModelMatrix * p3d_Vertex;
    world = pos.xyz;
    localPos = p3d_Vertex.xyz;
    normal = normalize(mat3(p3d_ModelMatrix)*p3d_Normal);
    paint = p3d_Color;
    shadowCoord = shadowVP * pos;
}
