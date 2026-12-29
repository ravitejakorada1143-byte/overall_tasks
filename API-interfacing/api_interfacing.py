import requests

TARGET_URL = "https://jsonplaceholder.typicode.com/posts"
#TARGET_URL = "https://jsonplaceholder.typicode.com/invalid-route"


class ClientError(Exception):
    pass


class ServerError(Exception):
    pass


try:
    response = requests.get(TARGET_URL)

    status_code = response.status_code

    if 200 <= status_code < 300:
        print("Success! Status code:", status_code)
        payload = response.json()

        title = payload[0].get("title", "Default Token").strip()
        body = payload[0].get("body", "Default Token").strip()

        print("Title:", title)
        print("Body:", body)
        print("Title length:", len(title))
        print("Body length:", len(body))

    elif 400 <= status_code < 500:
        print("Client error! Status code:", status_code)
        raise ClientError(f"Client error: HTTP {status_code}")

    elif 500 <= status_code < 600:
        print("Server error! Status code:", status_code)
        raise ServerError(f"Server error: HTTP {status_code}")

    else:
        print("Unexpected status code:", status_code)

except requests.exceptions.RequestException as e:
    print("Request failed:", e)

except ClientError as e:
    print("Handled custom exception:", e)

except ServerError as e:
    print("Handled custom exception:", e)