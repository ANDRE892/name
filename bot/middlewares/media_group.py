import asyncio
from typing import Any, Awaitable, Callable, Dict, List, Union
import logging

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject


class AlbumMiddleware(BaseMiddleware):
    """
    Middleware to group messages from a media group (album) into a single 'album' parameter.
    """
    def __init__(self, latency: float = 1.2):
        self.latency = latency
        self.albums: Dict[str, List[Message]] = {}
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any],
    ) -> Any:
        if not isinstance(event, Message) or not event.media_group_id:
            return await handler(event, data)

        # Collect messages in a media group
        group_id = event.media_group_id
        if group_id not in self.albums:
            self.albums[group_id] = [event]
            
            # Wait for more messages to arrive
            await asyncio.sleep(self.latency)
            
            # After waiting, get the collected album and call the handler
            album = self.albums.pop(group_id, [])
            data["album"] = album
            logging.info(f"AlbumMiddleware: Dispatching album {group_id} with {len(album)} messages to {handler.__name__ if hasattr(handler, '__name__') else 'handler'}")
            return await handler(event, data)
        else:
            # If group already exists, just append the current message and finish
            if group_id in self.albums:
                self.albums[group_id].append(event)
            return None
