from rest_framework import serializers

from apps.products.models import Category


class CategoryBaseReadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = [
            "slug",
            "name",
        ]


class CategoryListSerializer(CategoryBaseReadSerializer):
    parent_slug = serializers.SerializerMethodField()
    parent_name = serializers.SerializerMethodField()

    class Meta(CategoryBaseReadSerializer.Meta):
        fields = CategoryBaseReadSerializer.Meta.fields + [
            "parent_slug",
            "parent_name",
        ]

    # Use instead of treebeard's obj.get_parent()
    def get_parent(self, obj):
        node_map = self.context.get("node_map", {})

        if not node_map or obj.is_root():
            return None

        # 000400020002 -> 00040002
        parent_path = obj.path[: -obj.steplen]

        return node_map.get(parent_path)

    def get_parent_slug(self, obj):
        parent = self.get_parent(obj)
        return parent.slug if parent else None

    def get_parent_name(self, obj):
        parent = self.get_parent(obj)
        return parent.name if parent else None


class CategoryDetailSerializer(CategoryBaseReadSerializer):
    parent_slug = serializers.SerializerMethodField()
    parent_name = serializers.SerializerMethodField()

    class Meta(CategoryBaseReadSerializer.Meta):
        fields = CategoryBaseReadSerializer.Meta.fields + [
            "parent_slug",
            "parent_name",
        ]

    def get_parent(self, obj):
        # N.B. caching per serializer instance, not per object.
        # Unsafe (serializers can be reused with different objects, e.g. when serializing lists).
        # Used for learning only (category parent name is redundant).
        if not hasattr(self, "_obj_parent"):
            self._obj_parent = None if obj.is_root() else obj.get_parent()
        return self._obj_parent

    def get_parent_slug(self, obj):
        parent = self.get_parent(obj)
        return parent.slug if parent else None

    def get_parent_name(self, obj):
        parent = self.get_parent(obj)
        return parent.name if parent else None


class CategoryWriteSerializer(serializers.ModelSerializer):
    parent = (
        serializers.PrimaryKeyRelatedField(  # pyright: ignore[reportAssignmentType]
            queryset=Category.objects.all(),
            required=False,
            allow_null=True,
            write_only=True,
        )
    )

    class Meta:
        model = Category
        fields = [
            "name",
            "parent",
        ]

    def validate(self, attrs):
        # Prevent moving existing nodes via API
        if self.instance and "parent" in attrs:
            raise serializers.ValidationError(
                {"parent": "Changing parent is not allowed"}
            )
        return super().validate(attrs)

    def create(self, validated_data):
        parent = validated_data.pop("parent", None)

        if parent is None:
            return Category.add_root(**validated_data)

        return parent.add_child(**validated_data)
