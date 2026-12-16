shader_type spatial;
render_mode cull_disabled;

uniform sampler2D wear : filter_linear_mipmap, repeat_disable;
uniform vec3 pivot;
uniform bool rubber;
uniform bool command_variant = false;
uniform bool medical = false;
uniform bool sliding_door = false;
const vec3 DUST = vec3(.32, .254, .175);
const vec3 INK = vec3(.018, .020, .019);
const vec3 LABEL = vec3(.52, .45, .26);
varying vec3 rest;
varying vec3 local_normal;

void vertex() {
	// Door meshes stay in their closed coordinates throughout the slide.
	rest = VERTEX + pivot;
	local_normal = NORMAL;
}

vec2 atlas(float z, float y) {
	return vec2((7.0 - z) / 18.0, 1.0 - y / 4.5);
}

vec3 medical_mark(vec3 paint, vec2 uv, float visible) {
	vec2 badge = abs(uv);
	float feather = clamp(max(fwidth(uv.x),fwidth(uv.y)),.004,.095);
	float panel = 1.0-smoothstep(1.0-feather,1.0+feather,max(badge.x,badge.y));
	float cross = min(max(badge.x-.231,badge.y-.735),max(badge.x-.735,badge.y-.231));
	float arm = 1.0-smoothstep(-feather,feather,cross);
	vec3 decal = mix(vec3(.79,.775,.71),vec3(.57,.027,.035),arm);
	return mix(paint,decal,panel*visible);
}

void fragment() {
	float side = smoothstep(.34, .82, abs(local_normal.x));
	// Sample a second projection on curved surfaces. Mixing the samples keeps
	// the seams straight and avoids distorting streaks around the nose.
	vec3 mask = texture(wear, atlas(rest.z, rest.y)).rgb;
	vec2 angled = texture(wear, atlas(rest.z + .45*rest.x, rest.y + .28*rest.x)).rg;
	float patina = mix(angled.r, mask.r, side) - .5;
	// Mirror only the lettering within its field, leaving panel seams aligned.
	float center = rest.z < -7.0 ? -8.91 : -4.42;
	float letter_z = rest.x < 0.0 && rest.z < -2.0 ? 2.0*center-rest.z : rest.z;
	float ink = texture(wear, atlas(letter_z, rest.y)).b;
	// The alternate serial is packed above the height of the cabin in the same atlas.
	if (command_variant && abs(rest.z + 8.91) < .36 && abs(rest.y - 2.34) < .13) {
		ink = texture(wear, atlas(letter_z + 9.11, rest.y + 1.86)).b;
	} else if (medical && abs(rest.z + 8.91) < .36 && abs(rest.y - 2.34) < .13) {
		ink = texture(wear, atlas(letter_z + 10.11, rest.y + 1.86)).b;
	}
	float fade = smoothstep(1.9, 3.35, rest.y);
	vec3 base = COLOR.rgb * vec3(1.13, 1.15, 1.01);
	if (command_variant) {
		base *= vec3(1.035, 1.125, .89);
	}
	if (medical) {
		base *= vec3(1.11,1.065,.97);
	}
	vec3 paint = base * (1.0 + patina*1.48 + fade*.085);
	float chips = smoothstep(.65, .92, patina + .5);
	paint = mix(paint, vec3(.43), .42*chips);
	float outer = smoothstep(.38, .92, abs(rest.x));
	float lettering = (FRONT_FACING ? ink : 0.0) * side * smoothstep(.02, .10, abs(rest.x)) * (rest.z > 0.0 ? outer : 1.0);
	paint = mix(paint, rest.z > 0.0 ? LABEL : INK, lettering);
	if (!rubber && !sliding_door) {
		// The curved lower edge of the removable nose panel follows the cheek.
		float panel_edge = 1.392 + .168*pow(clamp(abs(rest.x)/.85,0.0,1.0),4.0);
		float seam = 1.0-smoothstep(.004,.015,abs(rest.y-panel_edge));
		seam *= smoothstep(5.96,6.20,rest.z) * smoothstep(.16,.42,local_normal.z);
		paint *= 1.0 - .28*seam;
	}
	if (medical && !rubber) {
		if (sliding_door) {
			// Rest-space coordinates keep the paint attached to the moving door.
			vec2 door = vec2((rest.z-.58)/.298,(rest.y-1.527)/.274);
			paint = medical_mark(paint,door,side);
		} else {
			vec2 nose = vec2(rest.x/.320, (.67*(rest.y-1.758)-.743*(rest.z-6.487))/.183);
			float nose_surface = smoothstep(.095,.41,local_normal.z) * smoothstep(6.02,6.17,rest.z);
			paint = medical_mark(paint,nose,nose_surface);
			vec2 roof = vec2(rest.x/.365,(rest.z-3.23)/.33);
			float roof_surface = smoothstep(2.94,3.04,rest.y) * smoothstep(.28,.65,local_normal.y);
			paint = medical_mark(paint,roof,roof_surface);
		}
	}
	float dirt = mix(angled.g, mask.g, side);
	if (rubber) {
		// The dark intake recesses also use tyre rubber. Keep them clean.
		paint = COLOR.rgb;
		dirt *= .43 * (1.0 - smoothstep(.46, .84, rest.y));
		chips = 0.0;
	}
	ALBEDO = mix(paint, DUST, dirt * .55);
	ROUGHNESS = clamp(.81 - patina*.26 + mask.g*.26, .56, .97);
	METALLIC = rubber ? 0.0 : .095 + .22*chips;
}
