from rest_framework import serializers

# Input Serializers
class AddItemInSerializer(serializers.Serializer):
    cart_id = serializers.IntegerField(required=False, allow_null=True)
    product_id = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=1)

class UpdateItemInSerializer(serializers.Serializer):
    cart_id = serializers.IntegerField(required=False, allow_null=True)
    quantity = serializers.IntegerField(min_value=0)

class GetCartInSerializer(serializers.Serializer):
    cart_id = serializers.IntegerField(required=False, allow_null=True)

# Output Serializers
class CartItemOutSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    product_id = serializers.IntegerField()
    quantity = serializers.IntegerField()
    price = serializers.FloatField()

class CartOutSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    owner = serializers.IntegerField(allow_null=True)
    session_key = serializers.CharField(allow_null=True)
    created_at = serializers.DateTimeField()
    total_sum = serializers.FloatField()
    items = CartItemOutSerializer(many=True)
