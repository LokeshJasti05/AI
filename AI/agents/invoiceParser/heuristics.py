from math import ceil

class Heuristics:
    def __init__(self):
        self.state_codes= {
            "27": "MAHARASHTRA",
            "09": "UTTAR PRADESH",
            "36": "TELANGANA",
            "37": "ANDHRA PRADESH",
            "08": "RAJASTHAN",
            "19": "WEST BENGAL",
            "29": "KARNATAKA",
            "33": "TAMILNADU",
        }

    def get_state(self,GSTIN : str):
        if not GSTIN or GSTIN in ["null", "None", ""]:
            return ""
        state_code = GSTIN[:2]
        return self.state_codes.get(state_code, "")

    def get_pan(self,GSTIN : str):
        if not GSTIN or GSTIN in ["null", "None", ""]:
            return ""
        pan = GSTIN[2:12]
        return pan

    def get_POS(self,GSTIN):
        if not GSTIN or GSTIN in ["null", "None", ""]:
            return ""
        return self.get_state(GSTIN)

    def get_total(self,base_amount,cgst,sgst,igst):
        return base_amount + cgst + sgst + igst

    def get_gst(self,cgst,sgst,igst,base_amount):
        if not base_amount or base_amount == 0:
            return 0
        tax = cgst + sgst + igst
        gst= (tax/base_amount)*100
        return ceil(gst)
    
