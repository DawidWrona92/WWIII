shader_type spatial;
render_mode cull_disabled;
uniform sampler2D wear : filter_linear_mipmap, repeat_disable;
varying vec3 p;
varying vec3 n;

void vertex() {
	p = VERTEX;
	n = NORMAL;
}

vec2 atlas(float z, float y) {
	return vec2((8.0-z)/20.0,1.0-y/5.0);
}

void fragment() {
	float side = smoothstep(.34,.81,abs(n.x));
	vec2 profile = texture(wear,atlas(p.z,p.y)).rg;
	vec2 top = texture(wear,atlas(p.z+.47*p.x,p.y-.48*p.x)).rg;
	vec2 mask = mix(top,profile,side);
	vec3 paint = mix(COLOR.rgb*vec3(1.05,1.055,1.14),vec3(.143,.184,.094),mask.r);
	float belly = 1.24+.17*max(0.0,1.0-p.z);
	paint = mix(paint,vec3(.234,.292,.302),1.0-smoothstep(belly-.065,belly+.065,p.y));
	float z = p.x < 0.0 && abs(p.z+6.42)<.56 ? -12.84-p.z : p.z;
	float ink = texture(wear,atlas(z,p.y)).b;
	vec3 fill = p.z < -4.0 ? vec3(.027,.031,.023) : vec3(.448,.032,.02);
	vec3 marking = mix(vec3(.64,.564,.389),fill,smoothstep(.53,.91,ink));
	paint = mix(paint,marking,side*smoothstep(.04,.39,ink));
	paint *= .28+1.44*mask.g;
	ALBEDO = mix(paint,vec3(.29,.215,.131),.34*(1.0-smoothstep(.47,1.47,p.y)));
	ROUGHNESS = .91-.23*mask.g;
	METALLIC = .05;
}
