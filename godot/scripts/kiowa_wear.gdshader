shader_type spatial;

uniform sampler2D wear : filter_linear_mipmap, repeat_disable;
uniform bool skid;
varying vec3 rest_pos;
varying vec3 rest_normal;

void vertex() {
	rest_pos = VERTEX;
	if (!skid) {
		// Keep the frontal panels on the lowered cabin and the stencils on the straight boom.
		rest_pos.y += .32 * smoothstep(-1.90, -.85, rest_pos.z);
	}
	rest_normal = NORMAL;
}

vec2 atlas(float z, float y) {
	return vec2((4.6-z)/10.8,1.0-y/3.2);
}

float rounded_box(vec2 point, vec2 size, float radius) {
	vec2 edge = abs(point)-size+radius;
	return length(max(edge,0.0))+min(max(edge.x,edge.y),0.0)-radius;
}

void fragment() {
	float side = smoothstep(.40,.86,abs(rest_normal.x));
	vec3 mask = texture(wear,atlas(rest_pos.z,rest_pos.y)).rgb;
	float blend = texture(wear,atlas(rest_pos.z+.47*rest_pos.x,rest_pos.y+.31*rest_pos.x)).r;
	float patina = mix(blend,mask.r,side)-.50;
	float dust = mask.g;
	vec3 paint = COLOR.rgb * (1.07 + 1.48*patina + .065*smoothstep(1.7,2.56,rest_pos.y));
	float exposed = smoothstep(.16,.33,patina);
	if (skid) {
		exposed = (1.0-smoothstep(.011,.044,rest_pos.y)) * (.31 + .52*mask.r);
		paint = mix(COLOR.rgb,vec3(.31,.304,.265),exposed*.50);
		dust *= .59;
	} else {
		paint = mix(paint,vec3(.38,.37,.31),exposed*.36);
		// Side doors are outlined on the curved skin below their individual panes.
		float front = rounded_box(vec2(rest_pos.z-2.217,rest_pos.y-1.46),vec2(.433,.61),.086);
		float rear = rounded_box(vec2(rest_pos.z-1.207,rest_pos.y-1.462),vec2(.473,.607),.091);
		float door = min(abs(front),abs(rear));
		float seam = 1.0-smoothstep(.009,.021,door);
		float door_surface = smoothstep(.53,.71,abs(rest_pos.x))*side;
		paint *= 1.0-.51*seam*door_surface;
		float bonnet = smoothstep(3.43,3.69,rest_pos.z)*smoothstep(1.02,1.22,rest_pos.y);
		bonnet *= smoothstep(.08,.51,rest_normal.y);
		paint *= 1.0-.41*bonnet;

		bool tail = rest_pos.z < -1.18;
		bool serial = rest_pos.y > 2.23 && rest_pos.z > 1.61;
		float anchor = tail ? -2.28 : 1.886;
		float stencil_z = rest_pos.x < 0.0 && (tail || serial) ? 2.0*anchor-rest_pos.z : rest_pos.z;
		float ink = texture(wear,atlas(stencil_z,rest_pos.y)).b;
		if (tail) {
			float width = .188+max(0.0,rest_pos.z+2.75)*.077;
			width += .11*smoothstep(-1.85,-1.19,rest_pos.z);
			ink *= 1.0-smoothstep(width,width+.035,abs(rest_pos.x));
		}
		vec3 stencil = tail ? vec3(.026,.026,.021) : vec3(.045,.044,.035);
		paint = mix(paint,stencil,ink*.86*side);
	}
	ALBEDO = mix(paint,vec3(.29,.233,.158),dust*.45);
	METALLIC = skid ? .31 + .28*exposed : .065 + .30*exposed;
	ROUGHNESS = clamp((skid ? .65 : .81) - .23*patina - .13*exposed + .21*dust,.42,.96);
}
