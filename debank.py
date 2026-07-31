from hashlib import sha256
from datetime import datetime as dt
from math import floor
from random import choice, random
from curl_cffi.requests import AsyncSession
import re

from fake_useragent import UserAgent

# from settings import PARSER_TIMEOUT

import json
import logging
from json import JSONDecodeError


# from pprint import pprint

PARSER_TIMEOUT = 10
logger = logging.getLogger(__name__)


def parse_wallet_from_json(out_str, address):

    try:
        stdout_json = json.loads(out_str)
        user_info = stdout_json["data"]
        logger.debug(f"Wallet {address} successfully parsed from debank: {user_info}")
        # print(stdout_json)
    except JSONDecodeError as err:
        logger.error(
            f"Something wrong with the parser - can't convert output data to dict: {err}"
        )
        raise err
    except KeyError as err:
        logger.error(err, exc_info=True)
        # print(stdout_json)
        raise err

    logger.debug(user_info)
    # pprint(user_info)

    if user_info["user"]["stats"].get("top_coins"):

        return {
            "address": address,
            "usd_value": 0,
            "coins": {},
            "is_scam": False
        }

    usd_value = user_info["user"]["desc"]["usd_value"]

    if user_info["user"]["stats"]:
        coins = {
            coin_dict["symbol"].upper(): {
                "amount": coin_dict["amount"],
                "price": coin_dict["price"],
            }
            for coin_dict in user_info["user"]["stats"]["top_coins"]
        }
    else:
        coins = {}

    is_scam = user_info["user"]["desc"]["is_scam"] is True

    return {
        "address": address,
        "usd_value": usd_value,
        "coins": coins,
        "is_scam": is_scam
    }


ua = UserAgent()

def xor_hash(h):
    rez1 = []
    rez2 = []
    for c in h:
        rez1.append(chr(ord(c) ^ 54))
        rez2.append(chr(ord(c) ^ 92))

    return ''.join(rez1), ''.join(rez2)


def signature(method, pathname, query, nonce, ts):
    # Input example
    # method = 'GET'
    # pathname = '/user'
    # query = 'id=0x53d877159bfe5c693aacc51a9c0c05b7ef70e52b'
    # nonce = 'dnNAOSWvzwmQiOQu52o7i0ohyaT7vnL89JvKD1tI'
    # ts = '1690786847' or 1690786847
    ts = f'{ts}'

    data1 = f'{method}\n{pathname}\n{query}'
    data2 = f'debank-api\nn_{nonce}\n{ts}'
    hash1 = sha256(data1.encode('utf-8')).hexdigest()
    hash2 = sha256(data2.encode('utf-8')).hexdigest()
    xor1, xor2 = xor_hash(hash2)
    h1 = sha256((xor1 + hash1).encode('utf-8'))
    h2 = sha256(xor2.encode() + h1.digest())
    return h2.hexdigest()


def get_timestamp():
    return floor(dt.now().timestamp())

def uuidv4():
    def replacer(match):
        r = floor(random() * 16) | 0
        if match.group(0) == 'x':
            return format(r, 'x')
        else:
            return format(r & 0x3 | 0x8, 'x')

    s = 'xxxxxxxx-xxxx-4xxx-bxxx-xxxxxxxxxxxx'
    return re.sub('[xb]', replacer, s)


def browser_uid():
    result = f'''{{"random_at": {get_timestamp()}, "random_id": {uuidv4().replace("-", "")}, "user_addr": null}}'''
    return result


# todo: make better error handling
async def parse_wallet_async(address, proxy=None):
    nonce = ''.join(choice("0123456789ABCDEFGHIJKLMNOPQRSTUVWXTZabcdefghiklmnopqrstuvwxyz") for _ in range(40))
    pathname = '/user'
    query = f'id={address}'
    ts = f'{get_timestamp()}'
    method = 'GET'

    sign = signature(method, pathname, query, nonce, ts)

    url = f'https://api.debank.com{pathname}?{query}'
    uid = browser_uid()

    headers = {
        "accept": "*/*",
        "accept-encoding": "gzip, deflate, br, zstd",
        "accept-language": "ru-RU,ru;q=0.9",
        "account": uid,
        "cache-control": "no-cache",
        "origin": "https://debank.com",
        "referer": "https://debank.com/",
        "sec-fetch-dest": "empty",
        "sec-fetch-mode": "cors",
        "sec-fetch-site": "same-site",
        "source": "web",
        "user-agent": ua.random,
        "x-api-nonce": f"n_{nonce}",
        "x-api-sign": sign,
        "x-api-ts": ts,
        "x-api-ver": "v2",
    }


    async with AsyncSession() as s:
        r = await s.get(url=url, headers=headers,
                        # http_version=CurlHttpVersion.V1_1,
                        timeout=PARSER_TIMEOUT,
                        impersonate="chrome120",
                        proxy=proxy)


    return parse_wallet_from_json(r.text, address)



if __name__ == "__main__":
    import asyncio
    res = asyncio.run(
        parse_wallet_async(
            # address="0x82745DE6953D6ec9e6ABcaDfFe9EB93dCB03BD6A",
            address="0x30d1bfa1efdd09bd74258da8002fa4bbcca5977e",
        )
    )
    print(res)




