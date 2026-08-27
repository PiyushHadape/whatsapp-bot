"""
Centralized Indian currency formatting utility.
"""

def format_inr(amount: float) -> str:
    """
    Format a number as Indian Rupees with proper Indian numbering.
    Examples:
        149      -> ₹149
        1499     -> ₹1,499
        12500    -> ₹12,500
        125000   -> ₹1,25,000
        1250000  -> ₹12,50,000
    """
    if amount < 0:
        return f"-{format_inr(-amount)}"
    
    amount = round(amount, 2)
    
    # Split integer and decimal parts
    int_part = int(amount)
    decimal_part = amount - int_part
    
    # Format integer part with Indian grouping
    s = str(int_part)
    if len(s) <= 3:
        formatted = s
    else:
        # Last 3 digits
        last3 = s[-3:]
        remaining = s[:-3]
        # Group remaining digits in pairs from right
        groups = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        formatted = ",".join(groups) + "," + last3
    
    # Add decimals if non-zero
    if decimal_part > 0.001:
        decimal_str = f"{decimal_part:.2f}"[1:]  # ".XX"
        return f"₹{formatted}{decimal_str}"
    
    return f"₹{formatted}"
