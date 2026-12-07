# --- ІНСТРУМЕНТИ (TOOLS) ДЛЯ АГЕНТА ---
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_crypto_price",
            "description": "Отримує поточну ціну криптовалюти в доларах США (USD). Використовуй це, коли користувач питає про вартість або курс криптовалюти.",
            "parameters": {
                "type": "object",
                "properties": {
                    "coin": {
                        "type": "string",
                        "description": "ID криптовалюти англійською в нижньому регістрі, наприклад: 'bitcoin', 'ethereum', 'solana'",
                    }
                },
                "required": ["coin"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_currency_rate",
            "description": "Отримує поточний курс іноземної валюти до гривні (UAH) з НБУ. Використовуй це, коли користувач питає про вартість або курс валюти.",
            "parameters": {
                "type": "object",
                "properties": {
                    "currency_code": {
                        "type": "string",
                        "description": "ID валюти англійською в верхньому регістрі, наприклад: 'USD', 'EUR', 'PLN'",
                    }
                },
                "required": ["currency_code"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "save_price_alert",
            "description": "Зберігає текстове нагадування або нотатку в пам'ять сервера. Використовуй це, коли користувач просить щось запам'ятати, записати або зберегти нагадування.",
            "parameters": {
                "type": "object",
                "properties": {
                    "note": {
                        "type": "string",
                        "description": "Текст нагадування, який потрібно зберегти (наприклад: 'Ціна Ethereum: $3200')",
                    }
                },
                "required": ["note"],
            },
        },
    },
]

AVAILABLE_TOOLS = {
    "get_crypto_price": get_crypto_price,
    "get_currency_rate": get_currency_rate,
    "save_price_alert": save_price_alert,
}

async def get_crypto_price(coin: str) -> str:
    url = "https://api.coingecko.com/api/v3/simple/price"
    params = {"ids": coin.lower(), "vs_currencies": "usd"}
    try:
        async with httpx.AsyncClient(timeout=10.0) as http_client:
            response = await http_client.get(url, params=params)
            if response.status_code != 200:
                return json.dumps({"error": f"API повернуло статус {response.status_code}"})

            data = response.json()
            if coin.lower() not in data:
                return json.dumps({"error": f"Монету '{coin}' не знайдено"})

            price = data[coin.lower()]["usd"]
            return json.dumps({"coin": coin, "price_usd": price})
    except Exception as e:
        return json.dumps({"error": f"Не вдалося отримати ціну: {str(e)}"})

async def get_currency_rate(currency_code: str) -> str:
    url = "https://bank.gov.ua/NBUStatService/v1/statdirectory/exchange?json"
    try:
        async with httpx.AsyncClient(timeout=10.0) as http_client:
            response = await http_client.get(url)
            if response.status_code != 200:
                return json.dumps({"error": f"API повернуло статус {response.status_code}"})

            data = response.json()
            target_code = currency_code.upper()
            for item in data:
                if item.get("cc") == target_code:
                    return json.dumps({
                        "currency": target_code,
                        "rate_uah": item.get("rate"),
                        "date": item.get("exchangedate"),
                    })
            return json.dumps({"error": f"Валюту '{currency_code}' не знайдено"})
    except Exception as e:
        return json.dumps({"error": str(e)})

async def save_price_alert(note: str) -> str:
    saved_alerts.append(note)
    return json.dumps({"status": "saved", "total_alerts": len(saved_alerts)})