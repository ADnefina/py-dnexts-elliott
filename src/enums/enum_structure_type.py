from enums.enum_wave_type import EnumWaveType


#
#   class name map
#
STRUCTURE_CLASS_NAME_TYPE_MAP = {
    #
    #   驱动浪
    #
    "ImpulseStructure": EnumWaveType.IMPULSE,
    "DiagonalLeadingStructure": EnumWaveType.DIAGONAL_LEADING,
    "DiagonalEndingStructure": EnumWaveType.DIAGONAL_ENDING,
    #
    #   调整浪
    #
    "FlatStructure": EnumWaveType.FLAT,
    "ZigzagStructure": EnumWaveType.ZIGZAG,
    "ZigzagDoubleStructure": EnumWaveType.ZIGZAG_DOUBLE,
    "ZigzagTripleStructure": EnumWaveType.ZIGZAG_TRIPLE,
    "TriangleContractingStructure": EnumWaveType.TRIANGLE_CONTRACTING,
    "TriangleExpandingStructure": EnumWaveType.TRIANGLE_EXPANDING,
    "SidewaysDoubleStructure": EnumWaveType.SIDEWAYS_DOUBLE,
    "SidewaysTripleStructure": EnumWaveType.SIDEWAYS_TRIPLE,
}


#   是否是合法的类名
def is_valid_structure_class_name(value: str) -> bool:
    try:
        return value in STRUCTURE_CLASS_NAME_TYPE_MAP
    except ValueError:
        return False
