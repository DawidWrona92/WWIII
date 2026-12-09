shader_type spatial;
render_mode unshaded, cull_disabled;

// Kuźnia's GLB quad is already scaled to the tree and cropped to the first atlas cell.
uniform sampler2D atlas : source_color, filter_linear, repeat_disable;
uniform int directions = 4;
uniform int rows = 3;
uniform float elevations[4];

void vertex() {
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
	vec4 color = texture(atlas, UV);
	if (color.a < 0.56) {
		discard;
	}
	vec3 clean = min(color.rgb / max(color.a, 0.62), vec3(1.0));
	ALBEDO = clean * vec3(0.95, 1.00, 0.92);
}
