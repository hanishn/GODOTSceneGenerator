extends Node2D

func _ready() -> void:
	var points := PackedVector2Array(Vector2.ZERO, Vector2.ONE)
	print(points.size())

