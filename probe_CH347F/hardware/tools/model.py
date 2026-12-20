"""CH347F-Variante: Bauteile und Netze (einzige Quelle fuer gen_sch.py).

Pins per Nummer oder Name; Netz None = No-Connect.
Netznamen aus Sicht des Targets: T0_RX geht zum RX des Targets (TXD0 des CH347F), T0_TX kommt vom TX des Targets.
Pin 1/3 des 20-poligen Steckers heissen wie bei J16 (Rev B) aus Sicht des Debuggers: 1 RXD = T0_TX, 3 TXD = T0_RX.
"""
PARTS = []
FP_R = "Resistor_SMD:R_0603_1608Metric"
FP_C = "Capacitor_SMD:C_0603_1608Metric"
FP_C10 = "Capacitor_SMD:C_0805_2012Metric"
FP_SOT236 = "Package_TO_SOT_SMD:SOT-23-6"
FP_SOT23 = "Package_TO_SOT_SMD:SOT-23"
LC = "omniprobe_lcsc:"


# LCSC-Nummern der R/C nach Wert, geprueft bei JLCPCB am 20.12.2026 (Basic, ausser 16k)
LCSC_R = {"0R": "C21189", "100R": "C22775", "1k": "C21190", "4k7": "C23162", "5k1": "C23186", "10k": "C25804", "16k": "C4210"}
LCSC_C = {"22p": "C1653", "100n": "C14663", "1u": "C15849", "DNP 1u": "C15849", "10u": "C15850", "22u": "C45783"}


def part(ref, lib, value, fp, pins, group, **kw):
    PARTS.append(dict(ref=ref, lib=lib, value=value, fp=fp, pins=pins, group=group, **kw))


def R(ref, val, a, b, group, **kw):
    kw.setdefault("lcsc", LCSC_R[val])
    part(ref, "Device:R", val, FP_R, {"1": a, "2": b}, group, **kw)


def C(ref, val, a, group, **kw):
    kw.setdefault("lcsc", LCSC_C[val])
    part(ref, "Device:C", val, FP_C10 if val in ("10u", "22u") else FP_C, {"1": a, "2": "GND"}, group, **kw)


def LED(ref, val, a, k, group, **kw):
    part(ref, "Device:LED", val, "LED_SMD:LED_0603_1608Metric", {"A": a, "K": k}, group, **kw)


# ---------------------------------------------------------------- USB-C
part("J1", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C (HRO TYPE-C-31-M-12)", LC + "USB_C_HRO_TYPE-C-31-M-12_SH",
     {"VBUS": "VBUS", "GND": "GND", "SHIELD": "GND", "CC1": "CC1", "CC2": "CC2", "D+": "USB_DP", "D-": "USB_DN",
      "SBU1": None, "SBU2": None}, "usb", lcsc="C165948")
R("R1", "5k1", "CC1", "GND", "usb")
R("R2", "5k1", "CC2", "GND", "usb")
part("U1", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", FP_SOT236,
     {"1": "USB_DP", "6": "USB_DP", "3": "USB_DN", "4": "USB_DN", "5": "VBUS", "2": "GND"}, "usb", lcsc="C7519")
C("C1", "100n", "VBUS", "usb")

# ---------------------------------------------------------------- Versorgung
part("U2", "Regulator_Linear:AMS1117-3.3", "AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
     {"VI": "VBUS", "VO": "+3V3", "GND": "GND"}, "pwr", lcsc="C6186")
C("C2", "10u", "VBUS", "pwr")
C("C3", "22u", "+3V3", "pwr")
C("C4", "100n", "+3V3", "pwr")
part("F1", "Device:Polyfuse", "PTC 0,2 A", "Fuse:Fuse_0805_2012Metric", {"1": "+3V3", "2": "3V3_EXT"}, "pwr", lcsc="C126816")
# Target-Versorgung immer 3,3 V und immer an (EN fest an +3V3); U4 begrenzt nur den Strom
part("U4", "OmniProbe:SY6280AAAC", "SY6280AAAC", LC + "SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BL",
     {"IN": "+3V3", "EN": "+3V3", "OUT": "VOUT", "ISET": "ISET", "GND": "GND"}, "pwr", lcsc="C207620")
R("R4", "16k", "ISET", "GND", "pwr")
# 5 V gibt es nur an J16 Pin 16, eigene Strombegrenzung, immer an
part("U3", "OmniProbe:SY6280AAAC", "SY6280AAAC", LC + "SOT-23-5_L3.0-W1.7-P0.95-LS2.8-BL",
     {"IN": "VBUS", "EN": "VBUS", "OUT": "5V_EXT", "ISET": "ISET_5V", "GND": "GND"}, "pwr", lcsc="C207620")
R("R3", "16k", "ISET_5V", "GND", "pwr")
C("C5", "1u", "VBUS", "pwr")
C("C19", "10u", "5V_EXT", "pwr")
C("C6", "1u", "+3V3", "pwr")
C("C7", "10u", "VOUT", "pwr")
R("R7", "1k", "VOUT", "LED_VOUT_A", "pwr")
LED("D1", "rot VOUT", "LED_VOUT_A", "GND", "pwr", lcsc="C2286")

# ---------------------------------------------------------------- CH347F
part("U5", "OmniProbe:CH347F", "CH347F", "Package_DFN_QFN:WQFN-28-1EP_4x4mm_P0.4mm_EP2.7x2.7mm",
     {"28": "USB_DP", "27": "USB_DN", "1": "XI", "2": "XO", "3": "CH_RST", "21": "+3V3", "6": "VIO", "20": "GND", "29": "GND",
      "23": "TCK_IO", "26": "TMS_IO", "25": "TDI_IO", "24": "TDO_IO", "9": "NRST_IO", "8": "LED_USB",
      "19": "TXD0_IO", "22": "RXD0_IO", "10": "DTR0", "18": "RTS0", "17": "LED_OCD",
      "4": "TXD1_IO", "5": "RXD1_IO", "11": "I2C_SCL", "12": "I2C_SDA",
      "7": None, "13": None, "14": None, "15": None, "16": None}, "ch", lcsc="C18221627")
part("Y1", "Device:Crystal_GND24", "8 MHz 20 pF", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
     {"1": "XI", "3": "XO", "2": "GND", "4": "GND"}, "ch", lcsc="C2682774")
C("C8", "22p", "XI", "ch")
C("C9", "22p", "XO", "ch")
R("R8", "4k7", "+3V3", "CH_RST", "ch", lcsc="C23162")
C("C10", "100n", "CH_RST", "ch")
C("C11", "100n", "+3V3", "ch")
C("C12", "10u", "+3V3", "ch")
R("R9", "0R", "VIO", "+3V3", "ch")
C("C13", "100n", "VIO", "ch")
R("R10", "1k", "+3V3", "LED_USB_A", "ch")
LED("D2", "gruen USB", "LED_USB_A", "LED_USB", "ch", lcsc="C2289")
R("R11", "1k", "+3V3", "LED_OCD_A", "ch")
LED("D3", "blau OpenOCD", "LED_OCD_A", "LED_OCD", "ch", lcsc="C2288")

# ---------------------------------------------------------------- Auto-Reset ESP32
for q, rb, rpu, rc, cc, sw, rs, base, emit, oc, out, name in (
        ("Q1", "R12", "R14", "R16", "C14", "SW2", "R18", "DTR0", "RTS0", "EN_OC", "T_EN", "RESET"),
        ("Q2", "R13", "R15", "R17", "C15", "SW3", "R19", "RTS0", "DTR0", "IO0_OC", "T_IO0", "BOOT")):
    part(q, "Transistor_BJT:MMBT3904", "MMBT3904", FP_SOT23, {"B": q + "_B", "E": emit, "C": oc}, "ar", lcsc="C20526")
    R(rb, "10k", base, q + "_B", "ar")
    R(rpu, "4k7", "+3V3", base, "ar", lcsc="C23162")
    R(rc, "10k", "+3V3", oc, "ar")
    C(cc, "DNP 1u", oc, "ar", dnp=True)
    part(sw, "Switch:SW_Push", name, "Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A", {"1": oc, "2": "GND"}, "ar", lcsc="C318884")
    R(rs, "100R", oc, out, "ar")

# ---------------------------------------------------------------- Schutz
for ref, a, b in (("R20", "TCK_IO", "TCK"), ("R21", "TMS_IO", "TMS"), ("R22", "TDI_IO", "TDI"), ("R23", "TDO_IO", "TDO"),
                  ("R24", "NRST_OD", "NRST"), ("R25", "TXD0_IO", "T0_RX"), ("R26", "RXD0_IO", "T0_TX"),
                  ("R27", "TXD1_IO", "T1_RX"), ("R28", "RXD1_IO", "T1_TX")):
    R(ref, "100R", a, b, "sig")
part("D4", "Device:D_Schottky", "B5819W", "Diode_SMD:D_SOD-123", {"K": "NRST_IO", "A": "NRST_OD"}, "sig", lcsc="C8598")
SRV = "OmniProbe:SRV05-4"
for ref, n, cap in (("U6", ("TCK", "TMS", "TDI", "TDO"), "C16"), ("U7", ("NRST", "T0_RX", "T0_TX", "T_EN"), "C17"),
                    ("U8", ("T1_RX", "T1_TX", "T_IO0", None), "C18")):
    part(ref, SRV, "SRV05-4", FP_SOT236, {"IO1": n[0], "IO2": n[1], "IO3": n[2], "IO4": n[3], "VN": "GND", "VP": "+3V3"}, "sig", lcsc="C2687126")
    C(cap, "100n", "+3V3", "sig")

# ---------------------------------------------------------------- Stecker (Referenzen wie Rev B)
part("J16", "Connector_Generic:Conn_02x10_Odd_Even", "Interfaces 20", "Connector_IDC:IDC-Header_2x10_P2.54mm_Vertical",
     {"1": "T0_TX", "2": "GND", "3": "T0_RX", "4": "3V3_EXT", "5": "VREF", "6": "I2C_SDA", "7": "TCK", "8": "I2C_SCL",
      "9": "GND", "10": "GND", "11": "TMS", "12": "3V3_EXT", "13": "NRST", "14": "VOUT", "15": "TDO", "16": "5V_EXT",
      "17": "TDI", "18": "T_EN", "19": "GND", "20": "T_IO0"}, "conn", lcsc="C429961")
prog = {"1": "T_EN", "2": "VOUT", "3": "T0_TX", "4": "GND", "5": "T0_RX", "6": "T_IO0"}
part("J6", "Connector_Generic:Conn_02x03_Odd_Even", "ESP32 PROG 2,54", LC + "IDC-TH_321006SG0ABK00A01", dict(prog), "conn", lcsc="C601936")
part("J7", "Connector_Generic:Conn_02x03_Odd_Even", "ESP32 PROG 1,27", LC + "CONN-SMD_6P-P1.27-LS5.8", dict(prog), "conn", lcsc="C42372553")
part("J2", "Connector_Generic:Conn_02x07_Odd_Even", "STDC14", LC + "IDC-SMD_14P-P1.27_HXJN1.27-14P",
     {"1": None, "2": None, "3": "VREF", "4": "TMS", "5": "GND", "6": "TCK", "7": "GND", "8": "TDO", "9": None, "10": "TDI",
      "11": "GND", "12": "NRST", "13": "T1_RX", "14": "T1_TX"}, "conn", lcsc="C42455944")
part("J4", "Connector_Generic:Conn_02x05_Odd_Even", "Debug 10 (Cortex/ESP32)", LC + "IDC-SMD_10P-P1.27-3220-10-0300-00",
     {"1": "VREF", "2": "TMS", "3": "GND", "4": "TCK", "5": "GND", "6": "TDO", "7": None, "8": "TDI", "9": "GND", "10": "NRST"},
     "conn", lcsc="C42372555")
JST = "Connector_Generic_MountingPin:Conn_01x0%d_MountingPin"
part("J8", JST % 3, "RPi SWD", LC + "CONN-SMD_3P-P1.00_MEGASTAR_ZX-SH1.0-3PWT", {"1": "TCK", "2": "GND", "3": "TMS", "MP": "GND"}, "conn", lcsc="C7430445")
part("J9", JST % 3, "RPi UART", LC + "CONN-SMD_3P-P1.00_MEGASTAR_ZX-SH1.0-3PWT", {"1": "T1_RX", "2": "GND", "3": "T1_TX", "MP": "GND"}, "conn", lcsc="C7430445")
part("J12", JST % 4, "Qwiic", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal",
     {"1": "GND", "2": "3V3_EXT", "3": "I2C_SDA", "4": "I2C_SCL", "MP": "GND"}, "conn", lcsc="C160404")
R("R29", "4k7", "+3V3", "I2C_SDA", "conn", lcsc="C23162")
R("R30", "4k7", "+3V3", "I2C_SCL", "conn", lcsc="C23162")
for i in (1, 2):
    part("H%d" % i, "Mechanical:MountingHole", "M2", "MountingHole:MountingHole_2.2mm_M2", {}, "mech")
