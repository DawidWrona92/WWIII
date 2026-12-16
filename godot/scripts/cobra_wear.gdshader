shader_type spatial;

uniform sampler2D wear : filter_linear_mipmap, repeat_disable;
uniform bool skid;
varying vec3 rest_pos;
varying vec3 rest_normal;

void vertex() {
	rest_pos = VERTEX;
	rest_normal = NORMAL;
}

vec2 atlas(float z, float y) {
	return vec2((7.0-z)/15.0,1.0-y/4.25);
}

void fragment() {
	float side = smoothstep(.40,.86,abs(rest_normal.x));
	vec3 mask = texture(wear,atlas(rest_pos.z,rest_pos.y)).rgb;
	float blend = texture(wear,atlas(rest_pos.z+.58*rest_pos.x,rest_pos.y+.31*rest_pos.x)).r;
	float patina = mix(blend,mask.r,side)-.50;
	float dust = mask.g;
	vec3 paint = COLOR.rgb * (1.09 + 1.53*patina);
	float exposed = smoothstep(.17,.33,patina);
	if (skid) {
		// Abrasion collects on the bottom and outside of the runner.
		exposed = (1.0-smoothstep(.012,.042,rest_pos.y)) * (.28 + .56*mask.r);
		paint = mix(COLOR.rgb,vec3(.29,.284,.253),exposed*.57);
		dust *= .64;
	} else {
		paint = mix(paint,vec3(.34,.341,.30),exposed*.44);
		float anchor = rest_pos.y > 2.61 ? -7.065 : -4.16;
		float stencil_z = rest_pos.x < 0.0 && rest_pos.z < -2.0 ? 2.0*anchor-rest_pos.z : rest_pos.z;
		float ink = texture(wear,atlas(stencil_z,rest_pos.y)).b;
		if (rest_pos.z < -2.0 && rest_pos.y < 2.61) {
			float width = .245 + max(0.0,rest_pos.z+4.0)*.05;
			ink *= 1.0-smoothstep(width,width+.043,abs(rest_pos.x));
		}
		paint = mix(paint,vec3(.45,.45,.385),ink*.88*side);
	}
	ALBEDO = mix(paint,vec3(.28,.225,.153),dust*.50);
	METALLIC = skid ? .31 + .28*exposed : .065 + .30*exposed;
	ROUGHNESS = clamp((skid ? .65 : .81) - .23*patina - .13*exposed + .21*dust,.42,.96);
}
