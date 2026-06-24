from collections import defaultdict
from itertools import chain
from typing import Type

from chessmaker.chess.base.board import Board, AfterNewPieceEvent
from chessmaker.chess.base.move_option import MoveOption
from chessmaker.chess.base.piece import Piece, BeforeGetMoveOptionsEvent, AfterMoveEvent
from chessmaker.chess.base.player import Player
from chessmaker.chess.base.position import Position
from chessmaker.chess.base.rule import Rule
from chessmaker.chess.pieces.king import King
from chessmaker.events import EventPriority


class FriendlyFire(Rule):
    def __init__(self, bonus_piece: dict = None):
        if bonus_piece is None:
            bonus_piece = defaultdict(lambda: None)
        self.bonus_piece: dict[Player, Position] = bonus_piece

    def on_join_board(self, board: Board):
        board.subscribe(BeforeGetMoveOptionsEvent, self.on_before_get_move_options, EventPriority.HIGH)
        board.subscribe(AfterMoveEvent, self.on_after_move, EventPriority.HIGH)

    def on_before_get_move_options(self, event: BeforeGetMoveOptionsEvent):
        piece = event.piece
        player = piece.player
        bonus = self.bonus_piece.get(player)

        if bonus is not None:
            if piece.position != bonus:
                event.set_move_options([])
            return

        sacrifice_options = self._friendly_sacrifice_options(piece)
        if sacrifice_options:
            event.set_move_options(list(event.move_options) + sacrifice_options)

    def _friendly_sacrifice_options(self, piece: Piece):
        board = piece.board
        source_position = piece.position
        player = piece.player
        opponent = next((p for p in board.players if p != player), None)
        if opponent is None:
            return []

        clone = board.clone()
        for square in clone:
            p = square.piece
            if (p is not None and p.player == player
                    and not isinstance(p, King)
                    and square.position != source_position):
                p.player = opponent

        clone_piece = clone[source_position].piece

        sacrifice_options = []
        for move_option in clone_piece._get_move_options():
            position = move_option.position
            real_piece = board[position].piece
            if (real_piece is not None and real_piece.player == player
                    and not isinstance(real_piece, King)):
                sacrifice_options.append(
                    MoveOption(position, captures={position}, extra=dict(friendly_sacrifice=True))
                )

        return sacrifice_options

    def on_after_move(self, event: AfterMoveEvent):
        player = event.piece.player
        if event.move_option.extra.get("friendly_sacrifice"):
            self.bonus_piece[player] = event.piece.position
            board = event.piece.board
            board.turn_iterator = chain([board.current_player], board.turn_iterator)
        elif self.bonus_piece.get(player) is not None:
            self.bonus_piece[player] = None

    def clone(self):
        return FriendlyFire(self.bonus_piece.copy())
