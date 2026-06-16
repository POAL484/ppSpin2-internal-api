
import websockets as webs
from websockets.asyncio.server import serve
import asyncio
import json

import enum

import config as c
c.Config()

class TwBotConnection(enum.Enum):
    NOT_CONNECTED = 0
    CONNECTED = 1

class ClientType(enum.Enum):
    TW_BOT = 'twitch-bot'
    TG_NOT = 'tg-not'
    
TYPES = {'twitch-bot': ClientType.TW_BOT, 'tg-not': ClientType.TG_NOT}

class Server:
    def __init__(self):
        self.tw_bot_status: TwBotConnection = TwBotConnection.NOT_CONNECTED
        self.tw_bot_connection: None | webs.ClientConnection = None

    async def tg_not_main(self, ws: webs.ClientConnection):
        msg = json.loads(await ws.recv())
        print("tg not new msg " + str(msg))
        if self.tw_bot_status:
            await self.tw_bot_connection.send(json.dumps({
                "op": "tg-not", "msg": msg
            }))
        await ws.send("ok")

    async def tw_bot_main(self, ws: webs.ClientConnection):
        self.tw_bot_connection = ws
        self.tw_bot_status = TwBotConnection.CONNECTED
        async for msg in ws:
            pass
        self.tw_bot_status = TwBotConnection.NOT_CONNECTED
        self.tw_bot_connection = None
        print("twitch bot disconnected")

    async def newConnection(self, ws: webs.ClientConnection):
        print("new connection")
        try:
            async with asyncio.timeout(30):
                client = json.loads(await ws.recv())
                if client['token'] != c.Config.cfg.TOKEN: return
                ws.ctype = TYPES[client['client']]
                print("authorized user " + client['client'])
                match ws.ctype:
                    case ClientType.TW_BOT:
                        await self.tw_bot_main(ws)
                    case ClientType.TG_NOT:
                        await self.tg_not_main(ws)
        except (TimeoutError, KeyError):
            print("connection failed by user")
            return

    async def _startServer(self):
        async with serve(self.newConnection, "0.0.0.0", c.Config.cfg.PORT) as ws_server:
            await ws_server.serve_forever()

    def run(self):
        asyncio.run(self._startServer())

Server().run()