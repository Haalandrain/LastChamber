#version 150
in vec3 world, localPos, normal;
in vec4 paint, shadowCoord;
uniform sampler2D patina;
uniform sampler2D depthMap;
uniform vec3 eye;
uniform vec4 lamps;
uniform float grade;
uniform float highlight;
out vec4 fragColor;

float shadow() {
    vec3 proj = shadowCoord.xyz/shadowCoord.w * 0.5 + 0.5;
    if (grade < 0.5 || proj.x<0.0 || proj.x>1.0 || proj.y<0.0 || proj.y>1.0) return 1.0;
    vec2 stepUV = 1.0/vec2(textureSize(depthMap,0));
    float lit = 0.0;
    for (int i=-1;i<=1;i+=2)
        for (int j=-1;j<=1;j+=2)
            lit += step(proj.z-0.002, texture(depthMap, proj.xy+vec2(i,j)*stepUV*0.66).x);
    return 0.39 + 0.1525*lit;
}

vec3 pointLight(vec3 pos, vec3 tint, vec3 norm, vec3 v, vec3 base, float gloss) {
    vec3 d = pos-world;
    vec3 l = normalize(d);
    float diffuse = max(dot(norm,l),0.0);
    float spec = pow(max(dot(normalize(l+v),norm),0.0), 8.0+gloss*55.0);
    return (diffuse*base + gloss*gloss*spec*.46) * tint / (1.0 + .32*dot(d,d));
}

void main() {
    vec3 n = normalize(normal);
    vec3 v = normalize(eye-world);
    vec2 uv = (localPos.xy + localPos.z * vec2(.63,.87)) * .42;
    vec3 stain = texture(patina, uv).rgb;
    vec3 base = paint.rgb*(.59 + stain.r*.61 + stain.g*.15);
    float gloss = paint.a*stain.b;
    float edge = pow(1.0 - abs(dot(v,n)), 2.0);
    vec3 light = vec3(.25,.285,.32)*base;
    light += pointLight(vec3(-1.6,-1.4,5.4),vec3(6.8,5.1,3.34)*lamps.x,n,v,base,gloss)*shadow();
    light += pointLight(vec3(3.1,1.55,3.4),vec3(1.16,2.72,3.25),n,v,base,gloss);
    light += pointLight(vec3(-2.8,3.15,2.65),vec3(4.9,.84,.32),n,v,base,gloss);
    light += pointLight(vec3(0,-1.25,1.33),vec3(1.85,.59,.25)*(.34+lamps.y*4.0),n,v,base,gloss);
    light += pointLight(vec3(0,3.6,4.2),vec3(2.7,1.51,.72),n,v,base,gloss);
    light += vec3(.14,.13,.12)*edge*gloss;
    if(paint.a>.95) light = paint.rgb*1.28;
    if(grade>.5) {
        float fog = smoothstep(7.0,16.0,length(world-eye));
        light = mix(light,vec3(.119,.115,.114),fog*.67);
    }
    light += highlight*(.11+edge)*vec3(1.0,.66,.27);
    fragColor = vec4(light,1.0);
}
