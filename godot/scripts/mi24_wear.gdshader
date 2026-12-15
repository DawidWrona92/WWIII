shader_type spatial;
render_mode cull_disabled;

uniform sampler2D wear : filter_linear_mipmap, repeat_disable;
varying vec3 p;
varying vec3 n;

void vertex() {
	p = VERTEX;
	// Map the shortened boom back to the original paint stations.
	p.z -= .87*clamp((-p.z-2.53)/(7.51-2.53),0.0,1.0);
	n = NORMAL;
}

vec2 atlas(float z, float y) {
	return vec2((8.0-z)/20.0, 1.0-y/5.0);
}

void fragment() {
	float side = smoothstep(.32,.84,abs(n.x));
	vec2 pattern = texture(wear,atlas(p.z,p.y)).rg;
	vec2 roof = texture(wear,atlas(p.z+.56*p.x,p.y-.26*p.x)).rg;
	vec2 mask = mix(roof,pattern,side);
	vec3 paint = mix(COLOR.rgb*vec3(1.16,1.15,1.29),vec3(.174,.20,.117),mask.r);
	float waterline = 1.32 + .85*smoothstep(1.3,8.5,-p.z);
	paint = mix(paint,vec3(.224,.377,.44),1.0-smoothstep(waterline-.03,waterline+.03,p.y));
	float z = p.z;
	if (p.x < 0.0 && abs(z+5.8)<.55) { z = -11.6-z; }
	if (p.x < 0.0 && abs(z+7.58)<.89) { z = -15.16-z; }
	float ink = texture(wear,atlas(z,p.y)).b;
	bool band = p.z < -6.6;
	vec3 edge = band ? vec3(.022,.019,.016) : vec3(.72,.67,.53);
	vec3 fill = band ? vec3(.79,.334,.022) : vec3(.53,.032,.029);
	paint = mix(paint,mix(edge,fill,smoothstep(.53,.92,ink)),side*smoothstep(.02,.33,ink));
	paint *= .28+1.44*mask.g;
	ALBEDO = mix(paint,vec3(.31,.237,.17),.31*(1.0-smoothstep(.45,1.13,p.y)));
	ROUGHNESS = .87-.18*mask.g;
	METALLIC = .05;
}
