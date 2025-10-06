"""
Conversão Científica Rigorosa: NO₂ Coluna (DU) → Concentração Superficial (ppb/μg/m³)

Baseado em física atmosférica e lei dos gases ideais.
Usa dados auxiliares do TEMPO: pressão, PBL height, e temperatura (POWER).
"""

import numpy as np
from typing import Optional, Dict, Tuple


# Constantes físicas
K_BOLTZMANN = 1.380649e-23  # J/K
M_NO2 = 46.0055  # g/mol (massa molar do NO₂)
AVOGADRO = 6.02214076e23  # moléculas/mol


def du_to_ppb_rigorous(
    du: float,
    pressure_pa: float,
    temperature_k: float,
    layer_height_m: float
) -> float:
    """
    Converte coluna de NO₂ (DU) para concentração (ppb) usando física rigorosa
    
    Fórmula:
    1. N_air = (P × h) / (k_B × T) / 10000  [moléculas/cm²]
    2. ppb = (DU × 2.69e16 / N_air) × 10⁹
    
    Args:
        du: Coluna de NO₂ em Dobson Units
        pressure_pa: Pressão atmosférica média da camada (Pa)
        temperature_k: Temperatura média da camada (K)
        layer_height_m: Espessura da camada atmosférica (m)
    
    Returns:
        Concentração de NO₂ em ppb
    """
    # Número de moléculas de ar por cm²
    N_air = (pressure_pa * layer_height_m) / (K_BOLTZMANN * temperature_k) / 1e4
    
    # Converter DU para ppb
    # 1 DU = 2.69e16 moléculas/cm²
    ppb = (du * 2.69e16 / N_air) * 1e9
    
    return ppb


def ppb_to_ug_m3(
    ppb: float,
    temperature_k: float,
    pressure_pa: float
) -> float:
    """
    Converte concentração de NO₂ de ppb para μg/m³
    
    Usa lei dos gases ideais: PV = nRT
    
    Args:
        ppb: Concentração em ppb
        temperature_k: Temperatura (K)
        pressure_pa: Pressão (Pa)
    
    Returns:
        Concentração em μg/m³
    """
    # Lei dos gases ideais
    # μg/m³ = (ppb × M × P) / (R × T)
    # onde R = 8.314 J/(mol·K)
    
    R = 8.314  # J/(mol·K)
    
    # ppb = partes por bilhão = 10⁻⁹
    # Converter para fração molar
    molar_fraction = ppb * 1e-9
    
    # Concentração molar (mol/m³)
    c_molar = (pressure_pa * molar_fraction) / (R * temperature_k)
    
    # Concentração em massa (μg/m³)
    ug_m3 = c_molar * M_NO2 * 1e6  # mol/m³ × g/mol × 10⁶ μg/g
    
    return ug_m3


def column_to_surface_concentration(
    column_molec_cm2: float,
    pbl_height_m: float,
    surface_pressure_hpa: float,
    surface_temperature_k: Optional[float] = None,
    use_du_method: bool = True
) -> Dict[str, float]:
    """
    Converte coluna troposférica de NO₂ para concentração superficial
    
    Dois métodos disponíveis:
    1. Método DU rigoroso (recomendado)
    2. Método empírico (fallback)
    
    Args:
        column_molec_cm2: Coluna troposférica (moléculas/cm²)
        pbl_height_m: Altura da camada limite planetária (m)
        surface_pressure_hpa: Pressão superficial (hPa)
        surface_temperature_k: Temperatura superficial (K), opcional
        use_du_method: Se True, usa método DU rigoroso
    
    Returns:
        Dict com concentrações em diferentes unidades e metadados
    """
    
    # Valores padrão se temperatura não fornecida
    if surface_temperature_k is None:
        surface_temperature_k = 288.15  # 15°C (temperatura média global)
    
    # Converter pressão de hPa para Pa
    pressure_pa = surface_pressure_hpa * 100
    
    # ========================================================================
    # MÉTODO 1: CONVERSÃO RIGOROSA VIA DU
    # ========================================================================
    if use_du_method:
        # Converter coluna para DU
        # 1 DU = 2.69e16 moléculas/cm²
        du = column_molec_cm2 / 2.69e16
        
        # Usar PBL height como espessura da camada
        layer_height = pbl_height_m
        
        # Converter DU → ppb (rigoroso)
        ppb = du_to_ppb_rigorous(
            du=du,
            pressure_pa=pressure_pa,
            temperature_k=surface_temperature_k,
            layer_height_m=layer_height
        )
        
        # Converter ppb → μg/m³ (rigoroso)
        ug_m3 = ppb_to_ug_m3(
            ppb=ppb,
            temperature_k=surface_temperature_k,
            pressure_pa=pressure_pa
        )
        
        method_used = "DU_rigorous"
    
    # ========================================================================
    # MÉTODO 2: CONVERSÃO EMPÍRICA (FALLBACK)
    # ========================================================================
    else:
        # Método empírico baseado em Lamsal et al. (2008)
        conversion_factor = 2.5e13  # molec·m/cm²
        
        # Concentração em ppb
        ppb = column_molec_cm2 / (pbl_height_m * conversion_factor)
        
        # Converter ppb para μg/m³
        pressure_correction = surface_pressure_hpa / 1013.25
        ug_m3 = ppb * (M_NO2 / 24.45) * pressure_correction
        
        method_used = "empirical"
    
    # ========================================================================
    # RETORNAR RESULTADO
    # ========================================================================
    return {
        "concentration_ppb": ppb,
        "concentration_ug_m3": ug_m3,
        "column_molec_cm2": column_molec_cm2,
        "column_du": column_molec_cm2 / 2.69e16,
        "pbl_height_m": pbl_height_m,
        "surface_pressure_hpa": surface_pressure_hpa,
        "surface_temperature_k": surface_temperature_k,
        "method": method_used
    }


def validate_conversion(
    column_molec_cm2: float,
    pbl_height_m: float,
    surface_pressure_hpa: float,
    temperature_k: float
) -> None:
    """
    Valida a conversão comparando método rigoroso vs empírico
    """
    print("="*80)
    print("VALIDAÇÃO DA CONVERSÃO NO₂")
    print("="*80)
    
    print(f"\n📊 DADOS DE ENTRADA:")
    print(f"   Coluna troposférica: {column_molec_cm2:.2e} moléculas/cm²")
    print(f"   Coluna em DU: {column_molec_cm2/2.69e16:.2f} DU")
    print(f"   PBL height: {pbl_height_m:.1f} m")
    print(f"   Pressão superficial: {surface_pressure_hpa:.2f} hPa")
    print(f"   Temperatura: {temperature_k:.2f} K ({temperature_k-273.15:.2f}°C)")
    
    # Método rigoroso
    result_rigorous = column_to_surface_concentration(
        column_molec_cm2=column_molec_cm2,
        pbl_height_m=pbl_height_m,
        surface_pressure_hpa=surface_pressure_hpa,
        surface_temperature_k=temperature_k,
        use_du_method=True
    )
    
    # Método empírico
    result_empirical = column_to_surface_concentration(
        column_molec_cm2=column_molec_cm2,
        pbl_height_m=pbl_height_m,
        surface_pressure_hpa=surface_pressure_hpa,
        surface_temperature_k=temperature_k,
        use_du_method=False
    )
    
    print(f"\n🔬 MÉTODO RIGOROSO (DU):")
    print(f"   NO₂: {result_rigorous['concentration_ppb']:.2f} ppb")
    print(f"   NO₂: {result_rigorous['concentration_ug_m3']:.2f} μg/m³")
    
    print(f"\n📐 MÉTODO EMPÍRICO:")
    print(f"   NO₂: {result_empirical['concentration_ppb']:.2f} ppb")
    print(f"   NO₂: {result_empirical['concentration_ug_m3']:.2f} μg/m³")
    
    # Diferença percentual
    diff_ppb = abs(result_rigorous['concentration_ppb'] - result_empirical['concentration_ppb'])
    diff_pct = (diff_ppb / result_rigorous['concentration_ppb']) * 100
    
    print(f"\n📊 DIFERENÇA:")
    print(f"   {diff_ppb:.2f} ppb ({diff_pct:.1f}%)")
    
    print("\n" + "="*80)


# ============================================================================
# TESTES
# ============================================================================

if __name__ == "__main__":
    print("="*80)
    print("TESTE: CONVERSÃO CIENTÍFICA RIGOROSA NO₂")
    print("="*80)
    
    # ========================================================================
    # TESTE 1: Valores típicos urbanos
    # ========================================================================
    print("\n" + "="*80)
    print("TESTE 1: Valores Típicos Urbanos (Los Angeles)")
    print("="*80)
    
    # Dados típicos do TEMPO para área urbana
    column = 5e15  # moléculas/cm² (típico urbano)
    pbl = 1000.0  # m (típico diurno)
    pressure = 1013.25  # hPa (nível do mar)
    temp = 298.15  # K (25°C)
    
    validate_conversion(column, pbl, pressure, temp)
    
    # ========================================================================
    # TESTE 2: Valores altos (poluição)
    # ========================================================================
    print("\n" + "="*80)
    print("TESTE 2: Alta Poluição")
    print("="*80)
    
    column = 1e16  # moléculas/cm² (alta poluição)
    pbl = 800.0  # m (PBL baixa = acúmulo)
    pressure = 1013.25  # hPa
    temp = 303.15  # K (30°C)
    
    validate_conversion(column, pbl, pressure, temp)
    
    # ========================================================================
    # TESTE 3: Valores baixos (área limpa)
    # ========================================================================
    print("\n" + "="*80)
    print("TESTE 3: Área Limpa")
    print("="*80)
    
    column = 2e15  # moléculas/cm² (baixa poluição)
    pbl = 1500.0  # m (PBL alta = dispersão)
    pressure = 1013.25  # hPa
    temp = 288.15  # K (15°C)
    
    validate_conversion(column, pbl, pressure, temp)
    
    # ========================================================================
    # TESTE 4: Exemplo do usuário (30 DU)
    # ========================================================================
    print("\n" + "="*80)
    print("TESTE 4: Exemplo do Usuário (30 DU)")
    print("="*80)
    
    du = 30.0
    column = du * 2.69e16  # Converter DU para moléculas/cm²
    pbl = 10000.0  # m (conforme exemplo)
    pressure = 800.0  # hPa (80 kPa conforme exemplo)
    temp = 260.0  # K (conforme exemplo)
    
    validate_conversion(column, pbl, pressure, temp)
    
    print("\n" + "="*80)
    print("✅ TESTES CONCLUÍDOS")
    print("="*80)
    print("\n💡 RECOMENDAÇÃO: Usar método DU rigoroso para maior precisão")
    print("   Especialmente importante quando temperatura varia significativamente")
