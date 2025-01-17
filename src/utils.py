from flask import Blueprint, jsonify, request
from datetime import datetime, timedelta

bp = Blueprint('utils', __name__)

@bp.route('/get_dates')
def get_dates():
    days = request.args.get('days', type=int)
    if days is None:
        days = 30  # Default value if 'days' parameter is not provided
    dates = []
    for i in range(days):
        date = datetime.now() - timedelta(days=i)
        dates.append(date.strftime("%Y-%m-%d"))
    return jsonify({'date_range': dates})

@bp.route('/get_currencies')
def get_currencies():
    currencies = [
        "BTC-GBP", "ETH-GBP", "USDT-GBP", "BNB-GBP", "USDC-GBP", "XRP-GBP", "ADA-GBP", "SOL-GBP", "DOGE-GBP",
        "MATIC-GBP", "HEX-GBP", "DOT-GBP", "DAI-GBP", "SHIB-GBP", "TRX-GBP", "UNI7083-GBP", "AVAX-GBP",
        "LTC-GBP", "ATOM-GBP", "ETC-GBP", "LINK-GBP", "FTT-GBP", "XLM-GBP", "CRO-GBP", "XMR-GBP", "ALGO-GBP",
        "BCH-GBP", "QNT-GBP", "FLOW-GBP", "VET-GBP", "FIL-GBP", "LUNC-GBP", "ICP-GBP", "HBAR-GBP", "EGLD-GBP",
        "XTZ-GBP", "MANA-GBP", "SAND-GBP", "CHZ-GBP", "AAVE-GBP", "EOS-GBP", "THETA-GBP", "BSV-GBP", "MKR-GBP",
        "AXS-GBP", "ZEC-GBP", "TUSD-GBP", "BTTOLD-GBP", "SNX-GBP", "MIOTA-GBP", "CAKE-GBP", "NEO-GBP",
        "GRT6719-GBP", "FTM-GBP", "HNT-GBP", "OMI-GBP", "RUNE-GBP", "CRV-GBP", "TWT-GBP", "DASH-GBP",
        "KAVA-GBP", "ENJ-GBP", "BAT-GBP", "STX4847-GBP", "ZIL-GBP", "DCR-GBP", "XDC-GBP", "1INCH-GBP",
        "COMP5692-GBP", "RVN-GBP", "LRC-GBP", "WAVES-GBP", "XEM-GBP", "HOT2682-GBP", "AR-GBP", "CELO-GBP",
        "DFI-GBP", "GNO-GBP", "CCXX-GBP", "ROSE-GBP", "BTG-GBP", "BAL-GBP", "KSM-GBP", "YFI-GBP", "QTUM-GBP",
        "TFUEL-GBP", "ANKR-GBP", "GLM-GBP", "IOTX-GBP", "RSR-GBP", "KDA-GBP", "OMG-GBP", "ONE3945-GBP",
        "ZRX-GBP", "HIVE-GBP", "SUSHI-GBP", "IOST-GBP", "ICX-GBP", "AMP-GBP", "SRM-GBP", "ABBC-GBP", "FLUX-GBP",
        "MCO-GBP", "ONT-GBP", "WAXP-GBP", "STORJ-GBP", "ZEN-GBP", "XCH-GBP", "SC-GBP", "SXP-GBP", "UMA-GBP",
        "SKL-GBP", "DGB-GBP", "LSK-GBP", "EWT-GBP", "CVC-GBP", "ERG-GBP", "CKB-GBP", "COTI-GBP", "MED-GBP",
        "VGX-GBP", "CELR-GBP", "VERI-GBP", "NU-GBP", "SYS-GBP", "WIN-GBP", "VLX-GBP", "SNT-GBP", "XNO-GBP",
        "ARDR-GBP", "RLC-GBP", "STEEM-GBP", "BNT-GBP", "DAG-GBP", "NMR-GBP", "CTSI-GBP", "FUN-GBP", "CTC-GBP",
        "ARRR-GBP", "REP-GBP", "STRAX-GBP", "ANT-GBP", "PHA-GBP", "RAY-GBP", "C98-GBP", "STMX-GBP", "MTL-GBP",
        "RBTC-GBP", "OXT-GBP", "ACH-GBP", "NKN-GBP", "FET-GBP", "MAID-GBP", "VTHO-GBP", "DERO-GBP", "WOZX-GBP",
        "ARK-GBP", "XWC-GBP", "MLN-GBP", "XVG-GBP", "DIVI-GBP", "ETN-GBP", "META-GBP", "AXEL-GBP", "TT-GBP",
        "VRA-GBP", "NEBL-GBP", "BAND-GBP", "TOMO-GBP", "CLV-GBP", "AVA-GBP", "GXC-GBP", "WAN-GBP", "KMD-GBP",
        "CET-GBP", "AE-GBP", "BCD-GBP", "MONA-GBP", "SBD-GBP", "ELA-GBP", "GRS-GBP", "FIO-GBP", "FIRO-GBP",
        "IRIS-GBP", "SERO-GBP", "NULS-GBP", "ADX-GBP", "GAS-GBP", "FRONT-GBP", "KIN-GBP", "KRT-GBP", "WTC-GBP",
        "CTXC-GBP", "BEAM-GBP", "HNS-GBP", "AION-GBP", "PIVX-GBP", "VITE-GBP", "CUDOS-GBP", "SOLVE-GBP",
        "MARO-GBP", "MWC-GBP", "DNT-GBP", "FSN-GBP", "BTM-GBP", "RSTR-GBP", "NMC-GBP", "XNC-GBP", "AMB-GBP",
        "NIM-GBP", "APL-GBP", "MIR7857-GBP", "PPC-GBP", "GBYTE-GBP", "OXEN-GBP", "WICC-GBP", "LBC-GBP", "VTC-GBP",
        "XHV-GBP", "QRL-GBP", "DMD-GBP", "WABI-GBP", "BTC2-GBP", "XCP-GBP", "SCP-GBP", "INSTAR-GBP", "NRG-GBP",
        "GO-GBP", "PZM-GBP", "QASH-GBP", "ZNN-GBP", "VAL-GBP", "NYE-GBP", "DIME-GBP", "PCX-GBP", "OBSR-GBP",
        "PART-GBP", "CRU-GBP", "DGD-GBP", "BEPRO-GBP", "RDD-GBP", "XMC-GBP", "ZYN-GBP", "ILC-GBP", "ATRI-GBP",
        "EDG-GBP", "MHC-GBP", "CHI-GBP", "POA-GBP", "GRIN-GBP", "NXS-GBP", "FCT-GBP", "BCN-GBP", "HC-GBP",
        "ZANO-GBP", "NAV-GBP", "SALT-GBP", "BIP-GBP", "NVT-GBP", "DTEP-GBP", "PPT-GBP", "NXT-GBP", "ADK-GBP",
        "PAY-GBP", "PAC-GBP", "OTO-GBP", "VSYS-GBP", "BHP-GBP", "PI-GBP", "GHOST-GBP", "SRK-GBP", "GRC-GBP",
        "SKY-GBP", "COLX-GBP", "SFT-GBP", "GAME-GBP", "REV-GBP", "XLT-GBP", "NLG-GBP", "ETP-GBP", "LCC-GBP",
        "SCC3986-GBP", "EMC2-GBP", "NAS-GBP", "DCN-GBP", "ACT-GBP", "DMCH-GBP", "UBQ-GBP", "WGR-GBP", "MIR-GBP",
        "AEON-GBP", "FTC-GBP", "INT-GBP", "BLOCK-GBP", "MAN-GBP", "VIN-GBP", "MRX-GBP", "FO-GBP", "OWC-GBP",
        "CMT2246-GBP", "GHOST5475-GBP", "BCA-GBP", "TRUE-GBP", "GLEEC-GBP", "DNA5234-GBP", "VEX-GBP", "HPB-GBP",
        "QRK-GBP", "IDNA-GBP", "MASS-GBP", "PLC-GBP", "BTX-GBP", "XSN-GBP", "BLK-GBP", "YOYOW-GBP", "HTML-GBP",
        "BHD-GBP", "SMART-GBP", "DYN-GBP", "MGO-GBP", "XMY-GBP", "LEDU-GBP", "PAI-GBP", "CUT-GBP", "XST-GBP",
        "FTX-GBP", "FAIR-GBP", "CURE-GBP", "WINGS-GBP", "SUB-GBP", "TRTL-GBP", "AYA-GBP", "POLIS-GBP", "HYC-GBP",
        "XRC-GBP", "HTDF-GBP", "GCC1531-GBP", "BPS-GBP", "NIX-GBP", "IOC-GBP", "PIN-GBP", "NYZO-GBP", "XBY-GBP",
        "TUBE-GBP", "PHR-GBP", "TERA-GBP", "XAS-GBP", "RINGX-GBP", "ERK-GBP", "MBC-GBP", "DDK-GBP", "USNBT-GBP",
        "ATB-GBP", "TNS-GBP", "FRST-GBP", "BPC-GBP", "COMP-GBP", "BST3997-GBP", "CCA-GBP", "SLS-GBP", "SPHR-GBP",
        "FLASH-GBP", "MIDAS-GBP", "ALIAS-GBP", "BONO-GBP", "AIB-GBP", "BONFIRE-GBP", "BDX-GBP", "ECC-GBP",
        "UNO-GBP", "CSC-GBP", "DUN-GBP", "RBY-GBP", "MTC6498-GBP", "JDC-GBP", "GRN-GBP", "BRC-GBP", "XUC-GBP",
        "LKK-GBP", "MINT-GBP", "DACC-GBP", "HNC-GBP", "MOAC-GBP"
    ]
    return jsonify(currencies=currencies)

