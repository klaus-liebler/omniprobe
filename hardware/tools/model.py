"""OmniProbe Rev A - single source of truth for parts and connectivity.

Pin maps use pin NUMBERS (str) or pin NAMES; a name maps every pin of that name.
Net None -> no-connect flag.
"""

PARTS = []   # dicts: ref, lib, value, fp, pins{}, group, extra fields
NOTES = {}

FP_R = "Resistor_SMD:R_0603_1608Metric"
FP_C = "Capacitor_SMD:C_0603_1608Metric"
FP_C10 = "Capacitor_SMD:C_0805_2012Metric"
FP_LED = "LED_SMD:LED_0603_1608Metric"
FP_SOT235 = "Package_TO_SOT_SMD:SOT-23-5"
FP_SOT236 = "Package_TO_SOT_SMD:SOT-23-6"


def part(ref, lib, value, fp, pins, group, **kw):
    d = dict(ref=ref, lib=lib, value=value, fp=fp, pins=pins, group=group)
    d.update(kw)
    PARTS.append(d)
    return d


def R(ref, val, a, b, group, fp=FP_R, **kw):
    return part(ref, "Device:R", val, fp, {"1": a, "2": b}, group, **kw)


def C(ref, val, a, b, group, fp=None, **kw):
    if fp is None:
        fp = FP_C10 if val.startswith("10u") else FP_C
    return part(ref, "Device:C", val, fp, {"1": a, "2": b}, group, **kw)


def LED(ref, val, k, a, group):
    return part(ref, "Device:LED", val, FP_LED, {"1": k, "2": a}, group)


# ---------------------------------------------------------------- USB / power in
part("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C (HRO TYPE-C-31-M-12)",
     "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
     {"VBUS": "VBUS", "GND": "GND", "SHIELD": "GND", "CC1": "CC1", "CC2": "CC2",
      "D+": "USB_DP", "D-": "USB_DN", "SBU1": None, "SBU2": None}, "usb")
R("R1", "5k1", "CC1", "GND", "usb")
R("R2", "5k1", "CC2", "GND", "usb")
part("U7", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", FP_SOT236,
     {"1": "USB_DP", "6": "USB_DP", "3": "USB_DN", "4": "USB_DN", "5": "VBUS", "2": "GND"}, "usb")
C("C1", "10u", "VBUS", "GND", "usb")

# ---------------------------------------------------------------- 3V3 system
part("U2", "Regulator_Linear:AP2112K-3.3", "AP2112K-3.3 (System)", FP_SOT235,
     {"VIN": "VBUS", "EN": "VBUS", "GND": "GND", "VOUT": "+3V3", "NC": None}, "pwr")
C("C2", "10u", "+3V3", "GND", "pwr")
C("C3", "1u", "VBUS", "GND", "pwr")

# ---------------------------------------------------------------- target power
part("U3", "Regulator_Linear:AP2112K-3.3", "AP2112K-3.3 (Target)", FP_SOT235,
     {"VIN": "VBUS", "EN": "VBUS", "GND": "GND", "VOUT": "TGT_3V3", "NC": None}, "tpwr")
C("C4", "10u", "TGT_3V3", "GND", "tpwr")
C("C5", "1u", "VBUS", "GND", "tpwr")
part("U4", "OmniProbe:TPS2051CDBV", "TPS2051CDBV (5V eFuse)", FP_SOT235,
     {"IN": "VBUS", "EN": "PWR_EN_5V", "OUT": "VOUT_SW", "~{FLT}": "PWR_ALERT", "GND": "GND"}, "tpwr")
part("U5", "OmniProbe:TPS2051CDBV", "TPS2051CDBV (3V3 eFuse)", FP_SOT235,
     {"IN": "TGT_3V3", "EN": "PWR_EN_3V3", "OUT": "VOUT_SW", "~{FLT}": "PWR_ALERT", "GND": "GND"}, "tpwr")
R("R3", "100k", "PWR_EN_5V", "GND", "tpwr")
R("R4", "100k", "PWR_EN_3V3", "GND", "tpwr")
R("R5", "10k", "PWR_ALERT", "+3V3", "tpwr")
C("C6", "1u", "VOUT_SW", "GND", "tpwr")
R("R6", "0R1 1%", "VOUT_SW", "VOUT", "tpwr", fp="Resistor_SMD:R_1206_3216Metric")
part("U6", "Sensor_Energy:INA226", "INA226", "Package_SO:VSSOP-10_3x3mm_P0.5mm",
     {"Vin+": "VOUT_SW", "Vin-": "VOUT", "Vbus": "VOUT", "VS": "+3V3", "GND": "GND",
      "A0": "GND", "A1": "GND", "SDA": "I2C_SDA", "SCL": "I2C_SCL", "~{Alert}": "PWR_ALERT"}, "tpwr")
C("C7", "100n", "+3V3", "GND", "tpwr")
R("R7", "4k7", "I2C_SDA", "+3V3", "tpwr")
R("R8", "4k7", "I2C_SCL", "+3V3", "tpwr")
C("C8", "10u", "VOUT", "GND", "tpwr")
R("R9", "1k", "VOUT", "LED_VOUT", "tpwr")
LED("D2", "red VOUT", "GND", "LED_VOUT", "tpwr")
R("R10", "100k", "VREF", "VREF_SENSE", "tpwr")
R("R11", "100k", "VREF_SENSE", "GND", "tpwr")
C("C9", "100n", "VREF_SENSE", "GND", "tpwr")

# ---------------------------------------------------------------- ESP32-S3
GPIO = {
    "IO0": "BTN_BOOT", "IO1": "VREF_SENSE", "IO2": "LA0_IO", "IO3": "PWR_ALERT",
    "IO4": "TCK_IO", "IO5": "TMS_IO", "IO6": "TDI_IO", "IO7": "TDO_IO",
    "IO8": "NRST_IO", "IO9": "NTRST_IO", "IO10": "TRX_IO", "IO11": "TTX_IO",
    "IO12": "TEN_IO", "IO13": "TIO0_IO", "IO14": "PWR_EN_5V", "IO15": "PWR_EN_3V3",
    "IO16": "I2C_SDA", "IO17": "I2C_SCL", "IO18": "LED_STATUS",
    "IO19": "USB_DN", "IO20": "USB_DP", "IO21": "BTN_USER",
    "IO35": "QWIIC_SCL", "IO36": "LA1_IO", "IO37": "LA2_IO",
    "IO38": "LCD_BL", "IO39": "LCD_SCK", "IO40": "LCD_MOSI", "IO41": "LCD_DC", "IO42": "LCD_CS",
    "TXD0": "TXD0", "RXD0": "LA3_IO", "IO45": None, "IO46": None, "IO47": "QWIIC_SDA", "IO48": "LCD_RST",
}
pins = dict(GPIO)
pins.update({"GND": "GND", "3V3": "+3V3", "EN": "CHIP_EN"})
part("U1", "RF_Module:ESP32-S3-WROOM-1", "ESP32-S3-WROOM-1-N8R2", "RF_Module:ESP32-S3-WROOM-1", pins, "mcu")
C("C10", "10u", "+3V3", "GND", "mcu")
C("C11", "100n", "+3V3", "GND", "mcu")
R("R12", "10k", "+3V3", "CHIP_EN", "mcu")
C("C12", "1u", "CHIP_EN", "GND", "mcu")
part("SW2", "Switch:SW_Push", "RESET", "Button_Switch_SMD:SW_SPST_TL3342", {"1": "CHIP_EN", "2": "GND"}, "mcu")
R("R13", "10k", "+3V3", "BTN_BOOT", "mcu")
part("SW1", "Switch:SW_Push", "BOOT", "Button_Switch_SMD:SW_SPST_TL3342", {"1": "BTN_BOOT", "2": "GND"}, "mcu")
R("R14", "10k", "+3V3", "BTN_USER", "mcu")
part("SW3", "Switch:SW_Push", "USER", "Button_Switch_SMD:SW_SPST_TL3342", {"1": "BTN_USER", "2": "GND"}, "mcu")
R("R15", "1k", "LED_STATUS", "LED_ST_A", "mcu")
LED("D1", "green STATUS", "GND", "LED_ST_A", "mcu")
part("TP1", "Connector:TestPoint", "TXD0", "TestPoint:TestPoint_Pad_D1.0mm", {"1": "TXD0"}, "mcu")

# ---------------------------------------------------------------- target signal conditioning
SER = [("R16", "TCK_IO", "TCK"), ("R17", "TMS_IO", "TMS"), ("R18", "TDI_IO", "TDI"),
       ("R19", "TDO_IO", "TDO"), ("R20", "NRST_IO", "NRST"), ("R21", "NTRST_IO", "NTRST"),
       ("R22", "TRX_IO", "T_RX"), ("R23", "TTX_IO", "T_TX"), ("R24", "TEN_IO", "T_EN"),
       ("R25", "TIO0_IO", "T_IO0")]
for ref, a, b in SER:
    R(ref, "47R", a, b, "sig")
part("U8", "Power_Protection:ESDA6V1-5SC6", "ESDA6V1-5SC6", FP_SOT236,
     {"IO1": "TCK", "IO2": "TMS", "IO3": "TDI", "IO4": "TDO", "IO5": "NRST", "GND": "GND"}, "sig")
part("U9", "Power_Protection:ESDA6V1-5SC6", "ESDA6V1-5SC6", FP_SOT236,
     {"IO1": "NTRST", "IO2": "T_RX", "IO3": "T_TX", "IO4": "T_EN", "IO5": "T_IO0", "GND": "GND"}, "sig")

# ---------------------------------------------------------------- target connectors
part("J2", "Connector_Generic:Conn_02x07_Odd_Even", "STDC14 (STM32)",
     "Connector_PinHeader_1.27mm:PinHeader_2x07_P1.27mm_Vertical_SMD",
     {"1": None, "2": None, "3": "VREF", "4": "TMS", "5": "GND", "6": "TCK", "7": "GND", "8": "TDO",
      "9": None, "10": "TDI", "11": "GND", "12": "NRST", "13": "T_RX", "14": "T_TX"}, "conn")
j3 = {str(i): "GND" for i in range(4, 21, 2)}
j3.update({"1": "VREF", "2": None, "3": "NTRST", "5": "TDI", "7": "TMS", "9": "TCK", "11": None,
           "13": "TDO", "15": "NRST", "17": None, "19": "J3_PIN19"})
part("J3", "Connector_Generic:Conn_02x10_Odd_Even", "ARM JTAG 20", "Connector_IDC:IDC-Header_2x10_P2.54mm_Vertical", j3, "conn")
part("JP1", "Jumper:SolderJumper_2_Open", "VOUT->J3.19", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
     {"1": "VOUT", "2": "J3_PIN19"}, "conn")
part("J4", "Connector_Generic:Conn_02x05_Odd_Even", "Cortex Debug 10",
     "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD",
     {"1": "VREF", "2": "TMS", "3": "GND", "4": "TCK", "5": "GND", "6": "TDO", "7": None, "8": "TDI",
      "9": "GND", "10": "NRST"}, "conn")
part("J5", "Connector_Generic:Conn_02x05_Odd_Even", "ESP-Prog JTAG",
     "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical_SMD",
     {"1": "VOUT", "2": "TMS", "3": "GND", "4": "TCK", "5": "GND", "6": "TDO", "7": "GND", "8": "TDI",
      "9": "GND", "10": None}, "conn")
prog = {"1": "T_EN", "2": "VOUT", "3": "T_TX", "4": "GND", "5": "T_RX", "6": "T_IO0"}
part("J6", "Connector_Generic:Conn_02x03_Odd_Even", "ESP-Prog PROG 2.54", "Connector_IDC:IDC-Header_2x03_P2.54mm_Vertical", dict(prog), "conn")
part("J7", "Connector_Generic:Conn_02x03_Odd_Even", "ESP-Prog PROG 1.27",
     "Connector_PinHeader_1.27mm:PinHeader_2x03_P1.27mm_Vertical_SMD", dict(prog), "conn")
part("J8", "Connector_Generic_MountingPin:Conn_01x03_MountingPin", "RPi SWD",
     "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal",
     {"1": "TCK", "2": "GND", "3": "TMS", "MP": "GND"}, "conn")
part("J9", "Connector_Generic_MountingPin:Conn_01x03_MountingPin", "RPi UART",
     "Connector_JST:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal",
     {"1": "T_RX", "2": "GND", "3": "T_TX", "MP": "GND"}, "conn")
part("J10", "Connector_Generic:Conn_01x06", "SWD (Nucleo CN4)", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
     {"1": "VREF", "2": "TCK", "3": "GND", "4": "TMS", "5": "NRST", "6": "TDO"}, "conn")
part("J11", "Connector_Generic:Conn_01x06", "ESP UART", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
     {"1": "VOUT", "2": "GND", "3": "T_TX", "4": "T_RX", "5": "T_EN", "6": "T_IO0"}, "conn")

# ---------------------------------------------------------------- user I/O
part("J12", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "Qwiic",
     "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
     {"1": "GND", "2": "+3V3", "3": "QWIIC_SDA", "4": "QWIIC_SCL", "MP": "GND"}, "ui")
R("R26", "4k7", "QWIIC_SDA", "+3V3", "ui")
R("R27", "4k7", "QWIIC_SCL", "+3V3", "ui")
part("J13", "Connector_Generic:Conn_01x08", "LCD 1.47in ST7789 172x320 (BL CS DC RES SDA SCL VDD GND)", "OmniProbe:LCD_1.47in_ST7789_172x320_Module_Socket",
     {"1": "GND", "2": "+3V3", "3": "LCD_SCK", "4": "LCD_MOSI", "5": "LCD_RST", "6": "LCD_DC", "7": "LCD_CS", "8": "LCD_BL"}, "ui")
C("C13", "10u", "+3V3", "GND", "ui")

# ---------------------------------------------------------------- power flags
PWR_FLAGS = ["VBUS", "GND", "VOUT_SW"]

GROUP_TITLES = {
    "usb": "USB-C, ESD", "pwr": "3V3 System", "tpwr": "Target-Versorgung: eFuse 5V/3V3, Strommessung INA226, VTref",
    "mcu": "ESP32-S3, Reset/Boot, Status", "sig": "Target-Signale: 47R Serie + ESD",
    "conn": "Target-Steckverbinder", "ui": "Display, Qwiic, Befestigung", "la": "Logikanalysator-Eingaenge (4 Kanaele, 100R + ESD)",
}

# ---------------------------------------------------------------- logic analyzer inputs (4 ch)
for i, (ref, a) in enumerate((("R28", "LA0_IO"), ("R29", "LA1_IO"), ("R30", "LA2_IO"), ("R31", "LA3_IO"))):
    R(ref, "100R", a, "LA%d" % i, "la")
part("U10", "Power_Protection:ESDA6V1-5SC6", "ESDA6V1-5SC6", FP_SOT236,
     {"IO1": "LA0", "IO2": "LA1", "IO3": "LA2", "IO4": "LA3", "IO5": "GND", "GND": "GND"}, "la")
part("J14", "Connector_Generic:Conn_01x06", "Logic Analyzer", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
     {"1": "GND", "2": "LA0", "3": "LA1", "4": "LA2", "5": "LA3", "6": "GND"}, "la")

# ---------------------------------------------------------------- mechanics: 4x M3 mounting holes
for i in range(1, 5):
    part("H%d" % i, "Mechanical:MountingHole", "M3", "MountingHole:MountingHole_3.2mm_M3", {}, "ui")
