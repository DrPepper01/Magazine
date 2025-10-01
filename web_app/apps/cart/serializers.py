from rest_framework import serializers

# Output Serializers (Input validation теперь через Pydantic)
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
