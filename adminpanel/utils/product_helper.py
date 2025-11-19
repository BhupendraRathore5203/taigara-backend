import uuid
import random
import string
from django.db import transaction
from django.shortcuts import get_object_or_404

from seller.models import Attribute, CategoryAttribute

def generate_sku(category, brand=None):
    """Generate automatic SKU based on category and brand"""
    category_code = category.slug.upper()[:4]
    brand_code = brand.slug.upper()[:3] if brand else "GEN"
    random_part = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    
    return f"{category_code}-{brand_code}-{random_part}"

def generate_barcode():
    """Generate EAN-13 compatible barcode"""
    # Start with EAN-13 country code for India (890)
    prefix = "890"
    # Generate random 9 digits
    random_part = ''.join(random.choices(string.digits, k=9))
    # Calculate check digit
    full_code = prefix + random_part
    check_digit = calculate_ean13_check_digit(full_code)
    
    return full_code + str(check_digit)

def calculate_ean13_check_digit(code):
    """Calculate EAN-13 check digit"""
    if len(code) != 12:
        raise ValueError("Code must be 12 digits for EAN-13 check digit calculation")
    
    total = 0
    for i, digit in enumerate(code):
        digit = int(digit)
        if i % 2 == 0:
            total += digit
        else:
            total += digit * 3
    
    return (10 - (total % 10)) % 10

def extract_attributes_from_payload(payload, category):
    """Extract and validate attribute values from payload"""
    attributes_data = []
    
    if payload.attributes:
        for attr_data in payload.attributes:
            attribute = get_object_or_404(Attribute, id=attr_data.attribute_id)
            
            # Validate attribute belongs to product's category
            if not CategoryAttribute.objects.filter(
                category=category, attribute=attribute
            ).exists():
                continue
            
            # Validate attribute value based on data type
            validated_value = validate_attribute_value(attribute, attr_data.value)
            if validated_value is not None:
                attributes_data.append({
                    "attribute_id": attribute.id,
                    "attribute_code": attribute.code,
                    "value": validated_value
                })
    
    return attributes_data

def validate_attribute_value(attribute, value):
    """Validate attribute value based on data type"""
    if value is None or value == "":
        return None
        
    try:
        if attribute.data_type == 'number':
            return float(value)
        elif attribute.data_type == 'boolean':
            return bool(value)
        elif attribute.data_type in ['select', 'multiselect']:
            # Validate against available options
            valid_options = list(attribute.options.values_list('value', flat=True))
            if value in valid_options:
                return value
            return None
        else:  # text, date, etc.
            return str(value)
    except (ValueError, TypeError):
        return None