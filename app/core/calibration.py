from __future__ import annotations


UNIT_TO_UM: dict[str, float] = {
    "nm": 0.001,
    "um": 1.0,
    "mm": 1000.0,
    "cm": 10000.0,
}

MICRO_SIGN_UNIT = "\u00b5m"
GREEK_MU_UNIT = "\u03bcm"


def normalize_unit(unit: str) -> str:
    normalized = unit.strip().lower()
    if normalized in {"um", MICRO_SIGN_UNIT, GREEK_MU_UNIT, "micron", "microns"}:
        return "um"
    if normalized in {"nm", "mm", "cm"}:
        return normalized
    raise ValueError(f"Unsupported length unit: {unit}")


def format_unit_for_display(unit: str) -> str:
    normalized = normalize_unit(unit)
    if normalized == "um":
        return MICRO_SIGN_UNIT
    return normalized


def convert_length_to_um(value: float, unit: str) -> float:
    if value <= 0:
        raise ValueError("Length value must be greater than 0.")

    normalized_unit = normalize_unit(unit)
    return value * UNIT_TO_UM[normalized_unit]


def convert_length_from_um(value_um: float, unit: str) -> float:
    if value_um < 0:
        raise ValueError("Length value must be greater than or equal to 0.")

    normalized_unit = normalize_unit(unit)
    return value_um / UNIT_TO_UM[normalized_unit]


def calculate_real_length_from_px(
    measured_pixels: float,
    output_unit: str,
    calibration_length_value: float,
    calibration_length_unit: str,
    calibration_pixels: float,
) -> float:
    if measured_pixels < 0:
        raise ValueError("Measured pixels must be greater than or equal to 0.")
    if calibration_length_value <= 0:
        raise ValueError("Calibration length must be greater than 0.")
    if calibration_pixels <= 0:
        raise ValueError("Calibration pixels must be greater than 0.")

    calibration_length_um = convert_length_to_um(calibration_length_value, calibration_length_unit)
    measured_length_um = measured_pixels / calibration_pixels * calibration_length_um
    return convert_length_from_um(measured_length_um, output_unit)


def calculate_scale_bar_px(
    scale_length_value: float,
    scale_length_unit: str,
    calibration_length_value: float,
    calibration_length_unit: str,
    calibration_pixels: float,
) -> int:
    if scale_length_value <= 0:
        raise ValueError("Scale bar length must be greater than 0.")
    if calibration_length_value <= 0:
        raise ValueError("Calibration length must be greater than 0.")
    if calibration_pixels <= 0:
        raise ValueError("Calibration pixels must be greater than 0.")

    scale_length_um = convert_length_to_um(scale_length_value, scale_length_unit)
    calibration_length_um = convert_length_to_um(calibration_length_value, calibration_length_unit)
    scale_bar_px = int(round(scale_length_um / calibration_length_um * calibration_pixels))
    if scale_bar_px < 1:
        raise ValueError("Scale bar is too small to draw.")
    return scale_bar_px
