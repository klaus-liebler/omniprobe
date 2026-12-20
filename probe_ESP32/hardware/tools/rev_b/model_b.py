"""OmniProbe Rev B - single source of truth for parts and connectivity.

Pin maps use pin NUMBERS (str) or pin NAMES; a name maps every pin of that name.
Net None -> no-connect flag.
Custom IC symbols (OmniProbe:*) come from icsym.py; pin numbers there are taken from the datasheets
(verified on protzklotz, see hardware/datasheets/PINOUTS_REV_B.md).
"""

PARTS = []
NOTES = {}

FP_R = "Resistor_SMD:R_0603_1608Metric"
FP_C = "Capacitor_SMD:C_0603_1608Metric"
FP_C10 = "Capacitor_SMD:C_0805_2012Metric"
FP_SOT235 = "Package_TO_SOT_SMD:SOT-23-5"
FP_SOT236 = "Package_TO_SOT_SMD:SOT-23-6"
FP_SOT23 = "Package_TO_SOT_SMD:SOT-23"
LCSC = "omniprobe_lcsc:"          # footprints imported with easyeda2kicad (names fixed after import)


def part(ref, lib, value, fp, pins, group, **kw):
    d = dict(ref=ref, lib=lib, value=value, fp=fp, pins=pins, group=group)
    d.update(kw)
    PARTS.append(d)
    return d


def R(ref, val, a, b, group, fp=FP_R, **kw):
    return part(ref, "Device:R", val, fp, {"1": a, "2": b}, group, **kw)


def C(ref, val, a, b, group, fp=None, **kw):
    if fp is None:
        fp = FP_C10 if val.startswith(("10u", "22u")) else FP_C
    return part(ref, "Device:C", val, fp, {"1": a, "2": b}, group, **kw)


# ================================================================ USB-C
part("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C (HRO TYPE-C-31-M-12)",
     LCSC + "USB_C_HRO_TYPE-C-31-M-12_SH",   # KiCad HRO footprint, shield pads renamed S1 -> SH (KiCad 10 symbol)
     {"VBUS": "VBUS", "GND": "GND", "SHIELD": "GND", "CC1": "CC1", "CC2": "CC2",
      "D+": "USB_DP", "D-": "USB_DN", "SBU1": None, "SBU2": None}, "usb", lcsc="C165948")
R("R1", "5k1", "CC1", "GND", "usb")
R("R2", "5k1", "CC2", "GND", "usb")
part("U7", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", FP_SOT236,
     {"1": "USB_DP", "6": "USB_DP", "3": "USB_DN", "4": "USB_DN", "5": "VBUS", "2": "GND"}, "usb", lcsc="C7519")
C("C1", "10u", "VBUS", "GND", "usb")

# ================================================================ power path: USB has priority, else target
# TPS2116: IN1 = VBUS (priority), IN2 = VOUT_SW (target side, before shunt -> INA226 sees probe's own draw)
part("U2", "OmniProbe:TPS2116", "TPS2116DRLR", LCSC + "SOT-583-8_L2.1-W1.6-P0.50-LS1.6-BL",
     {"VIN1": "VBUS", "VIN2": "VOUT_SW", "VOUT": "VSYS", "PR1": "MUX_PR1", "MODE": "VBUS",
      "ST": None, "GND": "GND"}, "pwr", lcsc="C3235557")
R("R3", "330k", "VBUS", "MUX_PR1", "pwr", note="V_th = 1.0 V*(1+330k/100k) = 4.3 V")
R("R4", "100k", "MUX_PR1", "GND", "pwr")
C("C2", "1u", "VOUT_SW", "GND", "pwr")
C("C21", "1u", "VBUS", "GND", "pwr")
C("C3", "10u", "VSYS", "GND", "pwr")

# ---------------------------------------------------------------- 3V3 buck-boost
part("U3", "OmniProbe:TPS63802", "TPS63802DLAR", LCSC + "VSON-10_L3.0-W2.0-P0.50-TL",
     {"VIN": "VSYS", "EN": "VSYS", "MODE": "GND", "L1": "BB_L1", "L2": "BB_L2",
      "VOUT": "+3V3", "FB": "BB_FB", "PG": None, "GND": "GND", "AGND": "GND"}, "pwr", lcsc="C2845237")
part("L1", "Device:L", "0.47u Isat>=5.4A (CR4020-R47N)", "Inductor_SMD:L_Changjiang_FNR4020S", {"1": "BB_L1", "2": "BB_L2"}, "pwr",
     lcsc="C7588645")
C("C4", "10u", "VSYS", "GND", "pwr")
C("C5", "22u", "+3V3", "GND", "pwr")
C("C6", "22u", "+3V3", "GND", "pwr")
R("R6", "511k", "+3V3", "BB_FB", "pwr", note="VOUT = 0.5 V*(1+511k/91k) = 3.31 V")
R("R7", "91k", "BB_FB", "GND", "pwr")

# (no 1V8 rail: display VDDIO runs at 3.3 V, ST7789P3 VDDI 1.65-3.3 V - Klaus 2026-11-30)

# ================================================================ target supply: 5 V / 3V3 switches, shunt, INA226
part("U5", "OmniProbe:SY6280AAC", "SY6280AAC (5V)", LCSC + "SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BL",
     {"IN": "VBUS", "EN": "PWR_EN_5V", "OUT": "VOUT_SW", "ISET": "ISET_5V", "GND": "GND"}, "tpwr", lcsc="C55136")
part("U6", "OmniProbe:SY6280AAC", "SY6280AAC (3V3)", LCSC + "SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BL",
     {"IN": "+3V3", "EN": "PWR_EN_3V3", "OUT": "VOUT_SW", "ISET": "ISET_3V3", "GND": "GND"}, "tpwr", lcsc="C55136")
R("R8", "13k7", "ISET_5V", "GND", "tpwr", note="I = 6800/R -> 0.5 A")
R("R9", "13k7", "ISET_3V3", "GND", "tpwr")
R("R10", "100k", "PWR_EN_5V", "GND", "tpwr")
R("R11", "100k", "PWR_EN_3V3", "GND", "tpwr")
C("C9", "1u", "+3V3", "GND", "tpwr")
R("R12", "0R1 1%", "VOUT_SW", "VOUT", "tpwr", fp="Resistor_SMD:R_1206_3216Metric")
part("U8", "Sensor_Energy:INA226", "INA226AIDGSR", "Package_SO:MSOP-10_3x3mm_P0.5mm",
     {"Vin+": "VOUT_SW", "Vin-": "VOUT", "Vbus": "VOUT", "VS": "+3V3", "GND": "GND",
      "A0": "GND", "A1": "GND", "SDA": "I2C_SDA", "SCL": "I2C_SCL", "~{Alert}": "PWR_ALERT"}, "tpwr",
     lcsc="C49851")
C("C10", "100n", "+3V3", "GND", "tpwr")
R("R13", "10k", "PWR_ALERT", "+3V3", "tpwr")
C("C11", "10u", "VOUT", "GND", "tpwr")
R("R14", "100k", "VREF", "VREF_SENSE", "tpwr")
R("R15", "100k", "VREF_SENSE", "GND", "tpwr")
C("C12", "100n", "VREF_SENSE", "GND", "tpwr")

# ================================================================ ESP32-S3-MINI-1-N4R2
GPIO = {  # provisional, re-assigned layout-driven (assign_gpio.py) once the footprint is placed
    "IO0": "BTN_BOOT",
    "IO1": "LA0_IO", "IO2": "LA1_IO", "IO3": "LA2_IO", "IO4": "VREF_SENSE",       # ADC1
    "IO5": "QWIIC_SDA", "IO6": "QWIIC_SCL", "IO7": "I2C_SDA", "IO8": "I2C_SCL",
    "IO9": "TP_INT", "IO10": "PWR_ALERT",
    "IO11": "TCK_IO", "IO12": "TMS_IO", "IO13": "TDI_IO", "IO14": "TDO_IO", "IO15": "NRST_IO",
    "IO16": "TRX_IO", "IO17": "TTX_IO", "IO18": "TEN_IO", "IO21": "TIO0_IO",
    "USB_D-": "USB_DN", "USB_D+": "USB_DP",  # pads 23/24 (IO19/IO20)
    "IO26": None,                                                                  # PSRAM on N4R2
    "IO33": "LCD_SCK", "IO34": "LCD_MOSI", "IO35": "LCD_DC", "IO36": "LCD_RST",
    "IO37": "LCD_BL", "IO38": "BUZZER", "IO39": "LED_STATUS",
    "IO40": "LA3_IO", "IO41": "LA4_IO", "IO42": "LA5_IO", "IO47": "LA6_IO", "IO48": "LA7_IO",
    "IO45": "PWR_EN_3V3", "IO46": "PWR_EN_5V",                                    # strapping: pulled low
    "TXD0": "TXD0", "RXD0": "RXD0",
}
pins = dict(GPIO)
pins.update({"GND": "GND", "3V3": "+3V3", "EN": "CHIP_EN"})
part("U1", "RF_Module:ESP32-S3-MINI-1", "ESP32-S3-MINI-1-N4R2", LCSC + "BULETM-SMD_ESP32-S3-MINI-1-N8", pins, "mcu",
     lcsc="C3013941")
C("C13", "22u", "+3V3", "GND", "mcu")
C("C14", "100n", "+3V3", "GND", "mcu")
R("R16", "10k", "+3V3", "CHIP_EN", "mcu")
C("C15", "1u", "CHIP_EN", "GND", "mcu")
part("SW2", "Switch:SW_Push", "RESET (seitlich, TS24CA)", LCSC + "SW-SMD_2P-TS24CA", {"1": "CHIP_EN", "2": "GND"}, "mcu",
     lcsc="C393942")
R("R17", "10k", "+3V3", "BTN_BOOT", "mcu")
part("SW1", "Switch:SW_Push", "BOOT (Kailh Choc V1 CPG135001D01)", LCSC + "KEY-TH_CPG135001D0X",
     {"1": "BTN_BOOT", "2": "GND"}, "mcu", lcsc="C400229", note="THT, hand-soldered; footprint origin offset (-2.5/4.85)")
# RGB status LED under BOOT: SK6812MINI-E reverse mount (bottom side, PCB cutout), 5 V (VBUS), data via 74AHCT1G125
part("D2", "LED:SK6812MINI", "SK6812MINI-E", LCSC + "LED-SMD_4P-L3.2-W2.8-LS5.9_SK6812MINI-E",
     {"VDD": "VBUS", "VSS": "GND", "DIN": "RGB_DIN", "DOUT": None}, "mcu", lcsc="C5149201",
     note="reverse mount, hand-soldered on bottom; add ~3.2x2.8 Edge.Cuts cutout")
C("C19", "100n", "VBUS", "GND", "mcu")
part("U14", "74xGxx:74AHCT1G125", "74AHCT1G125 (VCC 5V)", FP_SOT235,
     {"5": "VBUS", "3": "GND", "1": "GND", "2": "LED_STATUS", "4": "RGB_DO"}, "mcu")  # 1 ~OE, 2 A, 4 Y
R("R18", "330R", "RGB_DO", "RGB_DIN", "mcu")
C("C20", "100n", "VBUS", "GND", "mcu")
part("TP1", "Connector:TestPoint", "TXD0", "TestPoint:TestPoint_Pad_D1.0mm", {"1": "TXD0"}, "mcu")
part("TP2", "Connector:TestPoint", "RXD0", "TestPoint:TestPoint_Pad_D1.0mm", {"1": "RXD0"}, "mcu")

# ================================================================ display 1.83in ST7789P3 + touch, logic direct at 3.3 V (VDDIO = +3V3)
part("J13", "Connector_Generic:Conn_01x18", "LCD 1.83in 240x284 Touch (FPC 18p 0.5)", LCSC + "FPC-SMD_18P-P0.50_JS_AFC01-S18FCA-00",
     {"1": "GND", "2": "LCD_LEDK", "3": "+3V3", "4": "+3V3", "5": "GND", "6": "GND", "7": "LCD_DC", "8": "GND",
      "9": "LCD_SCK", "10": "LCD_MOSI", "11": "LCD_RST", "12": "GND", "13": "I2C_SCL", "14": "I2C_SDA",
      "15": "CHIP_EN", "16": "TP_INT", "17": "+3V3", "18": "GND"}, "ui", lcsc="C262666",
     note="pin 8 CS tied to GND (decided 2026-11-30); TP_RST = CHIP_EN")
C("C17", "10u", "+3V3", "GND", "ui")
R("R19", "4k7", "I2C_SDA", "+3V3", "ui")
R("R20", "4k7", "I2C_SCL", "+3V3", "ui")
# backlight: 3 LEDs parallel, anode on VDD inside the module, max 60 mA
R("R21", "6R8", "LCD_LEDK", "BL_D", "ui", note="(3.3-2.9 V)/6.8R = 59 mA max")
part("Q1", "Transistor_FET:AO3400A", "AO3400A", FP_SOT23, {"G": "BL_G", "S": "GND", "D": "BL_D"}, "ui", lcsc="C20917")
R("R22", "100R", "LCD_BL", "BL_G", "ui")
R("R23", "100k", "BL_G", "GND", "ui")

# ================================================================ buzzer (magnetic, MLT-8530)
part("BZ1", "Device:Buzzer", "MLT-8530", LCSC + "BUZ-SMD_4P-L8.5-W8.5-P8.50-BR", {"+": "BZ_P", "-": "BZ_D"}, "ui", lcsc="C94599")
R("R47", "10R", "+3V3", "BZ_P", "ui", note="limits coil current (16 Ohm, max 95 mA)")
part("D1", "Device:D", "1N4148WS", "Diode_SMD:D_SOD-323", {"K": "BZ_P", "A": "BZ_D"}, "ui", lcsc="C2128")
part("Q2", "Transistor_FET:AO3400A", "AO3400A", FP_SOT23, {"G": "BZ_G", "S": "GND", "D": "BZ_D"}, "ui", lcsc="C20917")
R("R24", "100R", "BUZZER", "BZ_G", "ui")
R("R25", "100k", "BZ_G", "GND", "ui")

# ================================================================ target signals: 100R series + rail clamp (3V3/GND)
SER = [("R26", "TCK_IO", "TCK"), ("R27", "TMS_IO", "TMS"), ("R28", "TDI_IO", "TDI"),
       ("R29", "TDO_IO", "TDO"), ("R30", "NRST_IO", "NRST"),
       ("R31", "TRX_IO", "T_RX"), ("R32", "TTX_IO", "T_TX"), ("R33", "TEN_IO", "T_EN"),
       ("R34", "TIO0_IO", "T_IO0")]
for ref, a, b in SER:
    R(ref, "100R", a, b, "sig")   # 100R limits back-feeding through the clamp diodes
# SRV05-4 (SOT-23-6): 1 IO1, 2 GND(VN), 3 IO2, 4 IO3, 5 VCC(VP), 6 IO4 - datasheets UMW C2687126 / MSKSEMI C2836319
SRV = "Power_Protection:SRV05-4"
part("U10", SRV, "SRV05-4", FP_SOT236, {"IO1": "TCK", "IO2": "TMS", "IO3": "TDI", "IO4": "TDO", "VN": "GND", "VP": "+3V3"},
     "sig", lcsc="C2687126")
part("U11", SRV, "SRV05-4", FP_SOT236, {"IO1": "NRST", "IO2": "T_RX", "IO3": "T_TX", "IO4": "T_EN", "VN": "GND", "VP": "+3V3"},
     "sig", lcsc="C2687126")
C("C22", "100n", "+3V3", "GND", "sig")
C("C23", "100n", "+3V3", "GND", "sig")

# ================================================================ target connectors
BOX = LCSC  # hanxia HX JN1.27 box headers, SMD
part("J2", "Connector_Generic:Conn_02x07_Odd_Even", "STDC14 (STM32)", BOX + "IDC-SMD_14P-P1.27_HXJN1.27-14P",
     {"1": None, "2": None, "3": "VREF", "4": "TMS", "5": "GND", "6": "TCK", "7": "GND", "8": "TDO",
      "9": None, "10": "TDI", "11": "GND", "12": "NRST", "13": "T_RX", "14": "T_TX"}, "conn", lcsc="C42455944")
part("J4", "Connector_Generic:Conn_02x05_Odd_Even", "Cortex Debug 10", BOX + "IDC-SMD_10P-P1.27-3220-10-0300-00",
     {"1": "VREF", "2": "TMS", "3": "GND", "4": "TCK", "5": "GND", "6": "TDO", "7": None, "8": "TDI",
      "9": "GND", "10": "NRST"}, "conn", lcsc="C42372555")
part("J5", "Connector_Generic:Conn_02x05_Odd_Even", "ESP-Prog JTAG", BOX + "IDC-SMD_10P-P1.27-3220-10-0300-00",
     {"1": "VOUT", "2": "TMS", "3": "GND", "4": "TCK", "5": "GND", "6": "TDO", "7": "GND", "8": "TDI",
      "9": "GND", "10": None}, "conn", lcsc="C42372555")
prog = {"1": "T_EN", "2": "VOUT", "3": "T_TX", "4": "GND", "5": "T_RX", "6": "T_IO0"}
part("J6", "Connector_Generic:Conn_02x03_Odd_Even", "ESP-Prog PROG 2.54",
     LCSC + "IDC-TH_321006SG0ABK00A01", dict(prog), "conn", lcsc="C601936")
part("J7", "Connector_Generic:Conn_02x03_Odd_Even", "ESP-Prog PROG 1.27", BOX + "CONN-SMD_6P-P1.27-LS5.8", dict(prog), "conn",
     lcsc="C42372553")
part("J8", "Connector_Generic_MountingPin:Conn_01x03_MountingPin", "RPi SWD", LCSC + "CONN-SMD_3P-P1.00_MEGASTAR_ZX-SH1.0-3PWT",
     {"1": "TCK", "2": "GND", "3": "TMS", "MP": "GND"}, "conn", lcsc="C7430445")
part("J9", "Connector_Generic_MountingPin:Conn_01x03_MountingPin", "RPi UART", LCSC + "CONN-SMD_3P-P1.00_MEGASTAR_ZX-SH1.0-3PWT",
     {"1": "T_RX", "2": "GND", "3": "T_TX", "MP": "GND"}, "conn", lcsc="C7430445")
part("J10", "Connector_Generic:Conn_01x06", "SWD (Nucleo CN4)", "Connector_PinSocket_2.54mm:PinSocket_1x06_P2.54mm_Vertical",
     {"1": "VREF", "2": "TCK", "3": "GND", "4": "TMS", "5": "NRST", "6": "TDO"}, "conn")

# ================================================================ Qwiic / I2C
part("J12", "Connector_Generic_MountingPin:Conn_01x04_MountingPin", "Qwiic",
     "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
     {"1": "GND", "2": "+3V3", "3": "QWIIC_SDA", "4": "QWIIC_SCL", "MP": "GND"}, "qwiic", lcsc="C160404")
part("J15", "Connector_Generic:Conn_01x04", "I2C (Buchse)", "Connector_PinSocket_2.54mm:PinSocket_1x04_P2.54mm_Vertical",
     {"1": "GND", "2": "+3V3", "3": "QWIIC_SDA", "4": "QWIIC_SCL"}, "qwiic")
R("R35", "4k7", "QWIIC_SDA", "+3V3", "qwiic")
R("R36", "4k7", "QWIIC_SCL", "+3V3", "qwiic")

# ================================================================ logic analyzer: 8 channels, 1k + clamp (5-V tolerant)
for i in range(8):
    R("R%d" % (37 + i), "1k", "LA%d_IO" % i, "LA%d" % i, "la")   # 5 V input: ~1 mA into the clamp
R("R45", "DNP 10k", "LA0_IO", "GND", "la", dnp=True, note="analog option LA0: R45 10k + R37 22k -> 0..10 V")
R("R46", "DNP 10k", "LA1_IO", "GND", "la", dnp=True, note="analog option LA1: R46 10k + R38 22k -> 0..10 V")
part("U12", SRV, "SRV05-4", FP_SOT236, {"IO1": "LA2", "IO2": "LA3", "IO3": "LA4", "IO4": "LA5", "VN": "GND", "VP": "+3V3"},
     "la", lcsc="C2687126")
part("U13", SRV, "SRV05-4", FP_SOT236, {"IO1": "LA6", "IO2": "LA7", "IO3": "T_IO0", "IO4": None, "VN": "GND", "VP": "+3V3"},
     "la", lcsc="C2687126")
C("C24", "100n", "+3V3", "GND", "la")
C("C25", "100n", "+3V3", "GND", "la")
# LA0/LA1 (analog option) and VREF (up to 5 V from the target): TVS to GND only
part("U15", "Power_Protection:ESDA6V1-5SC6", "ESDA6V1-5SC6", FP_SOT236,
     {"IO1": "LA0", "IO2": "LA1", "IO3": "VREF", "IO4": "GND", "IO5": "GND", "GND": "GND"}, "la")
# 2x08 2.54 socket (Klaus 2026-11-30): odd row = LA0..LA7, even row = GND/supplies
lapins = {str(2 * i + 1): "LA%d" % i for i in range(8)}
lapins.update({"2": "LA_5V", "4": "GND", "6": "LA_3V3", "8": "GND", "10": "GND", "12": "LA_3V3", "14": "GND", "16": "LA_5V"})
part("J14", "Connector_Generic:Conn_02x08_Odd_Even", "Logic Analyzer 2x08",
     "Connector_PinSocket_2.54mm:PinSocket_2x08_P2.54mm_Vertical", lapins, "la")
part("F1", "Device:Polyfuse", "0.2A PTC (5V)", "Fuse:Fuse_0805_2012Metric", {"1": "VBUS", "2": "LA_5V"}, "la")
part("F2", "Device:Polyfuse", "0.2A PTC (3V3)", "Fuse:Fuse_0805_2012Metric", {"1": "+3V3", "2": "LA_3V3"}, "la")

# ================================================================ mechanics: 4x M2
for i in range(1, 5):
    part("H%d" % i, "Mechanical:MountingHole", "M2", "MountingHole:MountingHole_2.2mm_M2", {}, "mech")

PWR_FLAGS = ["VBUS", "GND", "VOUT_SW", "VSYS"]

GROUP_TITLES = {
    "usb": "USB-C, ESD",
    "pwr": "Versorgung: Power-Mux USB vor Target, Buck-Boost 3V3",
    "tpwr": "Target-Versorgung: Schalter 5V/3V3, Strommessung INA226, VTref",
    "mcu": "ESP32-S3-MINI-1, Reset, BOOT mit LED",
    "ui": "Display 1.83in mit Touch (3,3 V), Backlight, Summer",
    "sig": "Target-Signale: 100R Serie + Klemmung 3V3/GND",
    "conn": "Target-Steckverbinder",
    "qwiic": "Qwiic / I2C",
    "la": "Logikanalysator: 8 Kanaele, 1k + Klemmung (5-V-tolerant)",
    "mech": "Befestigung",
}
