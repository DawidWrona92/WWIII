shader_type spatial;
render_mode cull_disabled;
uniform sampler2D wear : filter_linear_mipmap, repeat_disable;
uniform bool medical = false;
uniform vec3 model_offset;
varying vec3 p;
varying vec3 n;

void vertex() {
	p = VERTEX + model_offset;
	n = NORMAL;
}

vec2 atlas(float z, float y) {
	return vec2((8.0-z)/20.0,1.0-y/5.0);
}

float line_distance(vec2 point, vec2 start, vec2 end) {
	vec2 segment = end - start;
	float t = clamp(dot(point-start,segment)/dot(segment,segment),0.0,1.0);
	return length(point-start-segment*t);
}

float transport_door_seam(vec3 point) {
	vec2 profile = point.zy;
	// Follow the top and the forward edge of the closed clamshell doors.
	float top_line = line_distance(profile, vec2(-3.11,2.60), vec2(-1.54,2.60));
	float front_line = line_distance(profile, vec2(-1.54,2.60), vec2(-.92,1.00));
	float top_edge = min(top_line, front_line);
	float cut = 1.0-smoothstep(.008,.025,top_edge);
	// The aft portions of the two leaves meet on the belly and below the boom.
	float join = (1.0-smoothstep(.009,.027,abs(point.x)))
		* (1.0-smoothstep(2.585,2.615,point.y))
		* (1.0-smoothstep(-.91,-.865,point.z));
	return max(cut,join);
}

void fragment() {
	float side = smoothstep(.34,.81,abs(n.x));
	vec2 profile = texture(wear,atlas(p.z,p.y)).rg;
	vec2 top = texture(wear,atlas(p.z+.47*p.x,p.y-.48*p.x)).rg;
	vec2 mask = mix(top,profile,side);
	vec3 paint = mix(COLOR.rgb*vec3(1.05,1.055,1.14),vec3(.143,.184,.094),mask.r);
	float belly = 1.24+.17*max(0.0,1.0-p.z);
	vec3 underside = vec3(.234,.292,.302);
	if (medical) {
		paint = mix(vec3(.257,.285,.239),vec3(.153,.183,.156),mask.r*.65);
		underside = vec3(.159,.276,.332);
	}
	paint = mix(paint,underside,1.0-smoothstep(belly-.065,belly+.065,p.y));
	if (medical) {
		vec2 badge = abs(vec2(p.z - 2.495,p.y - 2.86));
		float edge = max(fwidth(length(badge)),.004);
		float disc = 1.0-smoothstep(.51-edge,.51+edge,length(badge));
		float cross = min(max(badge.x-.106,badge.y-.351),max(badge.x-.351,badge.y-.106));
		float red = 1.0-smoothstep(-edge,edge,cross);
		// Project the insignia onto the side skin, including the curved shoulder.
		vec3 emblem = mix(vec3(.761,.746,.669),vec3(.533,.038,.024),red);
		paint = mix(paint,emblem,disc*smoothstep(.86,1.16,abs(p.x)));
	} else {
		float z = p.x < 0.0 && abs(p.z+6.42)<.56 ? -12.84-p.z : p.z;
		float ink = texture(wear,atlas(z,p.y)).b;
		vec3 fill = p.z < -4.0 ? vec3(.027,.031,.023) : vec3(.448,.032,.02);
		vec3 marking = mix(vec3(.64,.564,.389),fill,smoothstep(.53,.91,ink));
		paint = mix(paint,marking,side*smoothstep(.04,.39,ink));
		paint *= 1.0 - .52*transport_door_seam(p);
	}
	paint *= .28+1.44*mask.g;
	ALBEDO = mix(paint,vec3(.29,.215,.131),.34*(1.0-smoothstep(.47,1.47,p.y)));
	ROUGHNESS = .91-.23*mask.g;
	METALLIC = .05;
}
