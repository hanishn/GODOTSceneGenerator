extends Node2D

const CAPTURE_PATH := "res://captures/blank_capture_project.png"

var _frames := 0

func _ready() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path("res://captures"))
	DisplayServer.window_set_title("blank_capture_project")

func _process(_delta: float) -> void:
	_frames += 1
	if _frames == 20:
		await RenderingServer.frame_post_draw
		var image := get_viewport().get_texture().get_image()
		var err := image.save_png(CAPTURE_PATH)
		if err == OK:
			print("GENERATED_SCENE: capture=%s" % ProjectSettings.globalize_path(CAPTURE_PATH))
			print("GENERATED_SCENE: PASS blank_capture_project")
			get_tree().quit(0)
		else:
			push_error("Could not save capture: %s" % err)
			get_tree().quit(1)
