#version 150
uniform sampler2D scene;
uniform sampler2D depthTex;
uniform vec4 fx;
in vec2 uv;
out vec4 fragColor;
float hash(vec2 p) { return fract(52.982*fract(dot(p,vec2(.06711,.00584)))); }
void main() {
    vec3 col = texture(scene,uv).rgb;
    vec2 px = 1.0/vec2(textureSize(scene,0));
    float depth = texture(depthTex,uv).r;
    vec3 soft = vec3(0);
    float occluded = 0;
    for(int i=0;i<8;i++) {
        float angle = float(i)*.785398;
        vec2 off = vec2(sin(angle),cos(angle))*px;
        vec3 sampleCol = texture(scene,uv+off*3.0).rgb;
        soft += sampleCol*.125;
        float dd = depth-texture(depthTex,uv+off*6.0).r;
        occluded += smoothstep(.00004,.00039,dd)*(1.0-smoothstep(.0005,.004,dd));
    }
    col = mix(col,soft,fx.z*smoothstep(.992,.997,depth)*.54);
    col *= 1.0-occluded*.047;
    col += max(soft-.61,vec3(0))*.29;
    col *= 1.0-.46*dot(uv-.5,uv-.5);
    col += (hash(gl_FragCoord.xy+floor(fx.x*19.0))-.5)*.017;
    col += vec3(.52,.095,.04)*fx.y;
    fragColor = vec4(col,1.0);
}
