shader_type spatial;

uniform sampler2D wear : filter_linear_mipmap, repeat_disable;
uniform vec3 pivot;
uniform bool rubber;
varying vec3 rest;
varying vec3 rest_normal;

void vertex() {
	rest = VERTEX + pivot;
	rest_normal = NORMAL;
}

vec2 atlas(float z, float y) {
	return vec2((8.0-z)/16.0, 1.0-y/6.0);
}

float rounded_box(vec2 point, vec2 size, float radius) {
	vec2 edge = abs(point)-size+radius;
	return length(max(edge,0.0))+min(max(edge.x,edge.y),0.0)-radius;
}

void fragment() {
	float side = smoothstep(.34,.82,abs(rest_normal.x));
	vec3 mask = texture(wear,atlas(rest.z,rest.y)).rgb;
	float soft_wear = texture(wear,atlas(rest.z+.47*rest.x,rest.y+.33*rest.x)).r;
	float patina = mix(soft_wear,mask.r,side)-.5;
	float dust = mask.g;
	vec3 paint = COLOR.rgb * (1.04 + patina*1.72);
	if (rubber) {
		paint = COLOR.rgb;
		dust *= .56*(1.0-smoothstep(.72,.93,rest.y));
	} else {
		// Read both stencils in the local direction of the viewer, with
		// fixed anchors on the tank and the rear pylon.
		float anchor = rest.y > 4.0 ? -6.54 : -.45;
		float stencil_z = rest.x < 0.0 ? 2.0*anchor-rest.z : rest.z;
		float stencil_mask = texture(wear,atlas(stencil_z,rest.y)).b;
		float lettering = side * smoothstep(.20,.43,abs(rest.x));
		paint = mix(paint,vec3(.024,.023,.019),stencil_mask*lettering*.91);
		if (rest.x < -1.13) {
			float door = rounded_box(vec2(rest.z-4.82,rest.y-1.96),vec2(.48,.91),.11);
			float seam = 1.0-smoothstep(.011,.026,abs(door));
			paint *= 1.0-.52*seam*side;
			paint = mix(paint,vec3(.29,.267,.207), .23*side*(1.0-smoothstep(.013,.029,abs(door-.024))));
		}
	}
	ALBEDO = mix(paint,vec3(.30,.23,.15),dust*.46);
	ROUGHNESS = clamp(.83 - patina*.26 + dust*.17,.65,.99);
	METALLIC = rubber ? 0.0 : .055;
}
