from django.conf import settings
import os
import logging
BASE_DIR=settings.BASE_DIR

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

"""
---------------------------------MISTRAL BASE CLASS----------------------------------------------------
"""

class MistralOCR:
    def __init__(self,client):
        self.client=client
        
    def ocr_local(self,path):

        uploaded_pdf = self.client.files.upload(
        file={
            "file_name": path,
            "content": open(path, "rb"),
        },
        purpose="ocr")  

        signed_url = self.client.files.get_signed_url(file_id=uploaded_pdf.id)
        ocr_response = self.client.ocr.process(
            model="mistral-ocr-latest",
            document={
                "type": "document_url",
                "document_url": signed_url.url,
            }
        )
        return ocr_response

    def ocr_url(self,url):
        ocr_response = self.client.ocr.process(
            model="mistral-ocr-latest",
            document={
                "type": "document_url",
                "document_url": url
            },
            include_image_base64=True
        )
        return ocr_response

    def ocr_image(self,url):
        ocr_response = self.client.ocr.process(
        model="mistral-ocr-latest",
        document={
            "type": "image_url",
            "image_url": url
        })
        return ocr_response

    def response_parser(self,data):
        big=[]
        l=data.pages
        for i in l:
            big.append(i.markdown)
        ans=""
        for i in big:
            ans+=i
        return ans




