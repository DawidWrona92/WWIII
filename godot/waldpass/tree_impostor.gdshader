shader_type spatial;
render_mode cull_disabled, diffuse_burley, specular_schlick_ggx;

// One card for all species: per instance (custom data) the layer of its atlas, the card's width, its foot and its height in metres.
uniform sampler2DArray atlas : source_color, filter_linear_mipmap, repeat_disable;
uniform int directions = 8;
uniform int rows = 3;
uniform float elevations[4];

#include "res://godot/air_life/cloud_shade.gdshaderinc"

varying vec2 cell_uv;
varying flat float daylight;
varying vec3 inst_tint;
varying flat float species;

void vertex() {
	daylight = cloud_light(MODEL_MATRIX[3].xz, TIME);
	cell_uv = vec2(UV.x * float(directions), UV.y * float(rows));
	inst_tint = COLOR.rgb;
	species = INSTANCE_CUSTOM.x;
	VERTEX = vec3(VERTEX.x * INSTANCE_CUSTOM.y, INSTANCE_CUSTOM.z + VERTEX.y * INSTANCE_CUSTOM.w, 0.0);
	vec3 local_camera = (inverse(MODEL_MATRIX) * vec4(CAMERA_POSITION_WORLD, 1.0)).xyz;
	float azimuth = degrees(atan(local_camera.x, local_camera.z));
	float index = mod(round(azimuth * float(directions) / 360.0), float(directions));
	float elevation = degrees(asin(clamp(normalize(local_camera).y, -1.0, 1.0)));
	int row = 0;
	for (int r = 1; r < rows; r++) {
		if (abs(elevation - elevations[r]) < abs(elevation - elevations[row])) {
			row = r;
		}
	}
	UV += vec2(index / float(directions), float(row) / float(rows));
	vec3 scale = vec3(length(MODEL_MATRIX[0].xyz), length(MODEL_MATRIX[1].xyz), length(MODEL_MATRIX[2].xyz));
	mat4 facing = mat4(INV_VIEW_MATRIX[0] * scale.x, INV_VIEW_MATRIX[1] * scale.y,
		INV_VIEW_MATRIX[2] * scale.z, MODEL_MATRIX[3]);
	MODELVIEW_MATRIX = VIEW_MATRIX * facing;
	MODELVIEW_NORMAL_MATRIX = mat3(MODELVIEW_MATRIX);
}

void fragment() {
	vec4 color = texture(atlas, vec3(UV, species));
	if (color.a < 0.52) {
		discard;
	}
	// Unpremultiply edge alpha cleanly; compensate painted-rts bake exposure (1.24) to match 3D LODs.
	vec3 clean = min(color.rgb / max(color.a, 0.65), vec3(1.0));
	ALBEDO = clean * inst_tint * daylight * vec3(0.90, 0.74, 0.50);
	// Soft spherical normal across the crown so the billboard responds smoothly to sun and sky light.
	vec2 centered = vec2((cell_uv.x - 0.5) * 1.15, (0.48 - cell_uv.y) * 1.15);
	NORMAL = normalize(vec3(centered.x, centered.y, 0.72));
	ROUGHNESS = 0.88;
	SPECULAR = 0.08;
	BACKLIGHT = vec3(0.12, 0.13, 0.05);
}
