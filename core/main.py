import asyncio

from twitchAPI.chat import Chat, EventData
from twitchAPI.oauth import UserAuthenticator
from twitchAPI.twitch import Twitch
from twitchAPI.type import AuthScope, ChatEvent

from config import config
from interfaces.overlay import OverlayBroadcaster
from modules.database import create_pool
from modules.raffle import make_commands

USER_SCOPE = [AuthScope.CHAT_READ, AuthScope.CHAT_EDIT, AuthScope.CHANNEL_MANAGE_BROADCAST]


class Worminator:
    def __init__(self):
        self.twitch = None
        self.discord = None
        self.pool = None
        self.chat = None
        self.raffle = None
        self.winners = []
        self.overlay = OverlayBroadcaster()

        self.db_queue = asyncio.Queue()
        self.db_worker_task = None
        self.db_stop_signal = object()

    async def db_worker(self):
        print("[DB WORKER] Started.")
        while True:
            item = await self.db_queue.get()
            if item is self.db_stop_signal:
                self.db_queue.task_done()
                print("[DB WORKER] Stop signal received. Exiting.")
                break

            func, args, future = item
            try:
                print(f"[DB WORKER] Running {func.__name__}")
                result = await func(*args)
                future.set_result(result)
            except Exception as e:
                print(f"[DB WORKER ERROR] {func.__name__}: {e}")
                future.set_exception(e)
            finally:
                self.db_queue.task_done()

    async def queue_db(self, func, *args):
        future = asyncio.get_running_loop().create_future()
        await self.db_queue.put((func, args, future))
        return await future

    async def stop(self):
        if self.db_worker_task:
            await self.db_queue.put(self.db_stop_signal)
            await self.db_worker_task
            self.db_worker_task = None

        if self.pool:
            await self.pool.close()
            self.pool = None

        if self.overlay:
            await self.overlay.stop()

    async def publish_overlay_state(self, state):
        if self.overlay:
            await self.overlay.set_state(state)

    async def on_ready(self, ready_event: EventData):
        await ready_event.chat.join_room(config.TARGET_CHANNEL)

        if not self.pool:
            self.pool = await create_pool()

        if not self.db_worker_task:
            self.db_worker_task = asyncio.create_task(self.db_worker())

        print(f"Bot has joined {config.TARGET_CHANNEL} channel.")

    async def start(self):
        self.twitch = await Twitch(config.TWITCH_APP_ID, config.TWITCH_APP_SECRET)
        auth = UserAuthenticator(self.twitch, USER_SCOPE)
        token, refresh_token = await auth.authenticate()
        await self.twitch.set_user_authentication(token, USER_SCOPE, refresh_token)

        self.chat = await Chat(self.twitch)
        self.chat.register_event(ChatEvent.READY, self.on_ready)

        raffle_commands = make_commands(self)
        for name, handler in raffle_commands.items():
            self.chat.register_command(name, handler)

        await self.overlay.start()
        self.chat.start()

        try:
            await asyncio.to_thread(input, "Worminator is online. Press ENTER to stop...\n")
        finally:
            self.chat.stop()
            await self.stop()
            await self.twitch.close()


def main():
    bot = Worminator()
    asyncio.run(bot.start())


if __name__ == "__main__":
    main()
