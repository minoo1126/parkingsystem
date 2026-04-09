import requests
import time

class TDXService:
    def __init__(self, client_id: str, client_secret: str):
        self.client_id = client_id
        self.client_id_secret = client_secret
        self.acccess_token = None
        self.token_expires_at = 0

    def get_token(self):
        if time.time() < self.token_expires_at:
            return self.acccess_token
        
        auth_url = "https://tdx.transportdata.tw/auth/realms/TDXConnect/protocol/openid-connect/token"
        payload = {
            'content-type': 'application/x-www-form-urlencoded',
            'grant_type': 'client_credentials',
            'client_id': self.client_id,
            'client_secret': self.client_secret
        }
        response = requests