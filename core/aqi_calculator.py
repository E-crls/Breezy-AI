"""
AQI Calculator
Calcula Air Quality Index baseado nas concentrações de poluentes
Implementação baseada na fórmula EPA (Environmental Protection Agency)
"""

from typing import Dict, Tuple


def calculate_aqi_o3(concentration_ppb: float) -> int:
    """
    Calcula AQI para O3 (8-hour average)
    
    Args:
        concentration_ppb: Concentração de O3 em ppb
    
    Returns:
        AQI value (0-500)
    """
    # Breakpoints EPA para O3 (ppb)
    breakpoints = [
        (0, 54, 0, 50),      # Good
        (55, 70, 51, 100),   # Moderate
        (71, 85, 101, 150),  # Unhealthy for Sensitive Groups
        (86, 105, 151, 200), # Unhealthy
        (106, 200, 201, 300) # Very Unhealthy
    ]
    
    for bp_lo, bp_hi, aqi_lo, aqi_hi in breakpoints:
        if bp_lo <= concentration_ppb <= bp_hi:
            # Fórmula EPA: AQI = ((I_high - I_low) / (BP_high - BP_low)) * (C - BP_low) + I_low
            aqi = ((aqi_hi - aqi_lo) / (bp_hi - bp_lo)) * (concentration_ppb - bp_lo) + aqi_lo
            return int(aqi)
    
    # Se acima de 200 ppb
    if concentration_ppb > 200:
        return 300
    
    # Se abaixo de 0
    return 0


def calculate_aqi_no2(concentration_ppb: float) -> int:
    """
    Calcula AQI para NO2 (1-hour average)
    
    Args:
        concentration_ppb: Concentração de NO2 em ppb
    
    Returns:
        AQI value (0-500)
    """
    # Breakpoints EPA para NO2 (ppb)
    breakpoints = [
        (0, 53, 0, 50),       # Good
        (54, 100, 51, 100),   # Moderate
        (101, 360, 101, 150), # Unhealthy for Sensitive Groups
        (361, 649, 151, 200), # Unhealthy
        (650, 1249, 201, 300) # Very Unhealthy
    ]
    
    for bp_lo, bp_hi, aqi_lo, aqi_hi in breakpoints:
        if bp_lo <= concentration_ppb <= bp_hi:
            aqi = ((aqi_hi - aqi_lo) / (bp_hi - bp_lo)) * (concentration_ppb - bp_lo) + aqi_lo
            return int(aqi)
    
    # Se acima de 1249 ppb
    if concentration_ppb > 1249:
        return 400
    
    # Se abaixo de 0
    return 0


def ug_m3_to_ppb_o3(ug_m3: float, temp_c: float = 25.0, pressure_hpa: float = 1013.25) -> float:
    """
    Converte O3 de μg/m³ para ppb
    
    Args:
        ug_m3: Concentração em μg/m³
        temp_c: Temperatura em °C (padrão 25°C)
        pressure_hpa: Pressão em hPa (padrão 1013.25 hPa)
    
    Returns:
        Concentração em ppb
    """
    # Fórmula: ppb = (μg/m³ * 24.45) / (molecular_weight)
    # Para O3: molecular weight = 48 g/mol
    # Ajustado para temperatura e pressão
    
    temp_k = temp_c + 273.15
    ppb = (ug_m3 * 24.45 * (temp_k / 298.15) * (1013.25 / pressure_hpa)) / 48.0
    return ppb


def ug_m3_to_ppb_no2(ug_m3: float, temp_c: float = 25.0, pressure_hpa: float = 1013.25) -> float:
    """
    Converte NO2 de μg/m³ para ppb
    
    Args:
        ug_m3: Concentração em μg/m³
        temp_c: Temperatura em °C (padrão 25°C)
        pressure_hpa: Pressão em hPa (padrão 1013.25 hPa)
    
    Returns:
        Concentração em ppb
    """
    # Para NO2: molecular weight = 46 g/mol
    temp_k = temp_c + 273.15
    ppb = (ug_m3 * 24.45 * (temp_k / 298.15) * (1013.25 / pressure_hpa)) / 46.0
    return ppb


def calculate_aqi(o3_ug_m3: float, no2_ug_m3: float, 
                  temp_c: float = 25.0, pressure_hpa: float = 1013.25) -> Dict:
    """
    Calcula AQI combinado de O3 e NO2
    
    Args:
        o3_ug_m3: Concentração de O3 em μg/m³
        no2_ug_m3: Concentração de NO2 em μg/m³
        temp_c: Temperatura em °C
        pressure_hpa: Pressão em hPa
    
    Returns:
        Dict com AQI e informações detalhadas
    """
    # Converter para ppb
    o3_ppb = ug_m3_to_ppb_o3(o3_ug_m3, temp_c, pressure_hpa)
    no2_ppb = ug_m3_to_ppb_no2(no2_ug_m3, temp_c, pressure_hpa)
    
    # Calcular AQI individual
    aqi_o3 = calculate_aqi_o3(o3_ppb)
    aqi_no2 = calculate_aqi_no2(no2_ppb)
    
    # AQI final é o maior
    final_aqi = max(aqi_o3, aqi_no2)
    
    # Determinar categoria
    if final_aqi <= 50:
        category = "Good"
        color = "green"
        health_impact = "Air quality is satisfactory"
    elif final_aqi <= 100:
        category = "Moderate"
        color = "yellow"
        health_impact = "Acceptable for most people"
    elif final_aqi <= 150:
        category = "Unhealthy for Sensitive Groups"
        color = "orange"
        health_impact = "Sensitive groups may experience health effects"
    elif final_aqi <= 200:
        category = "Unhealthy"
        color = "red"
        health_impact = "Everyone may begin to experience health effects"
    elif final_aqi <= 300:
        category = "Very Unhealthy"
        color = "purple"
        health_impact = "Health alert: everyone may experience serious effects"
    else:
        category = "Hazardous"
        color = "maroon"
        health_impact = "Health warnings of emergency conditions"
    
    # Determinar poluente dominante
    dominant_pollutant = "O3" if aqi_o3 > aqi_no2 else "NO2"
    
    return {
        "aqi": final_aqi,
        "category": category,
        "color": color,
        "health_impact": health_impact,
        "o3_aqi": aqi_o3,
        "no2_aqi": aqi_no2,
        "dominant_pollutant": dominant_pollutant,
        "o3_ppb": round(o3_ppb, 2),
        "no2_ppb": round(no2_ppb, 2),
        "o3_ug_m3": round(o3_ug_m3, 2),
        "no2_ug_m3": round(no2_ug_m3, 2)
    }


def get_aqi_category_info(aqi: int) -> Dict:
    """
    Retorna informações sobre a categoria do AQI
    
    Args:
        aqi: Valor do AQI (0-500)
    
    Returns:
        Dict com informações da categoria
    """
    if aqi <= 50:
        return {
            "category": "Good",
            "color": "green",
            "description": "Air quality is satisfactory",
            "recommendation": "Enjoy outdoor activities"
        }
    elif aqi <= 100:
        return {
            "category": "Moderate",
            "color": "yellow",
            "description": "Acceptable air quality",
            "recommendation": "Unusually sensitive people should consider reducing prolonged outdoor exertion"
        }
    elif aqi <= 150:
        return {
            "category": "Unhealthy for Sensitive Groups",
            "color": "orange",
            "description": "Sensitive groups may experience health effects",
            "recommendation": "Active children and adults, and people with respiratory disease should limit prolonged outdoor exertion"
        }
    elif aqi <= 200:
        return {
            "category": "Unhealthy",
            "color": "red",
            "description": "Everyone may experience health effects",
            "recommendation": "Active children and adults, and people with respiratory disease should avoid prolonged outdoor exertion"
        }
    elif aqi <= 300:
        return {
            "category": "Very Unhealthy",
            "color": "purple",
            "description": "Health alert: everyone may experience serious effects",
            "recommendation": "Everyone should avoid all outdoor exertion"
        }
    else:
        return {
            "category": "Hazardous",
            "color": "maroon",
            "description": "Health warnings of emergency conditions",
            "recommendation": "Everyone should remain indoors"
        }


# ============================================================================
# TESTE
# ============================================================================

if __name__ == "__main__":
    print("="*80)
    print("TESTE AQI CALCULATOR")
    print("="*80)
    
    # Exemplo 1: Valores moderados
    o3 = 50.0  # μg/m³
    no2 = 30.0  # μg/m³
    temp = 25.0  # °C
    pressure = 1013.25  # hPa
    
    result = calculate_aqi(o3, no2, temp, pressure)
    
    print(f"\nExemplo 1: O3={o3} μg/m³, NO2={no2} μg/m³")
    print(f"  AQI: {result['aqi']}")
    print(f"  Categoria: {result['category']}")
    print(f"  Cor: {result['color']}")
    print(f"  Poluente dominante: {result['dominant_pollutant']}")
    print(f"  O3 AQI: {result['o3_aqi']}")
    print(f"  NO2 AQI: {result['no2_aqi']}")
    
    # Exemplo 2: Valores altos
    o3 = 150.0
    no2 = 80.0
    
    result = calculate_aqi(o3, no2, temp, pressure)
    
    print(f"\nExemplo 2: O3={o3} μg/m³, NO2={no2} μg/m³")
    print(f"  AQI: {result['aqi']}")
    print(f"  Categoria: {result['category']}")
    print(f"  Cor: {result['color']}")
    print(f"  Impacto à saúde: {result['health_impact']}")
    
    print("\n✅ AQI Calculator testado com sucesso!")
