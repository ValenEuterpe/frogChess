from typing import Iterable, Type

from chessmaker.chess.base.move_option import MoveOption
from chessmaker.chess.base.piece import BeforeMoveEvent, AfterMoveEvent
from chessmaker.chess.pieces.pawn import Pawn


class MimicPawn(Pawn):
    @property
    def name(self):
        if self._borrowed_type is not None and not issubclass(self._borrowed_type, Pawn):
            return self._borrowed_type.name
        return "Pawn"

    def __init__(
            self,
            player,
            direction,
            promotions: Iterable[Type] = None,
            moved_turns_ago: int = -1,
            last_position=None,
            borrowed_type: Type["Pawn"] = None,
    ):
        super().__init__(player, direction, promotions, moved_turns_ago, last_position)
        self._borrowed_type = borrowed_type
        self._pending_capture_type = None
        self._was_borrowed = False

    def _get_move_options(self) -> Iterable[MoveOption]:
        if self._borrowed_type is not None:
            return self._compute_as(self._borrowed_type)
        return list(self._get_pawn_move_options())

    def _compute_as(self, piece_type: Type) -> Iterable[MoveOption]:
        if issubclass(piece_type, Pawn):
            return list(self._get_pawn_move_options())

        square = self.board[self.position]
        original = square.piece
        temp = piece_type(self.player)
        temp._board = self.board
        square._piece = temp
        try:
            return list(temp._get_move_options())
        finally:
            square._piece = original

    def _effective_type(self, piece) -> Type:
        if (isinstance(piece, MimicPawn)
                and piece._borrowed_type is not None
                and not issubclass(piece._borrowed_type, Pawn)):
            return piece._borrowed_type
        return type(piece)

    def _on_before_move(self, event: BeforeMoveEvent):
        super()._on_before_move(event)
        self._was_borrowed = self._borrowed_type is not None
        self._pending_capture_type = None
        if not self._was_borrowed:
            for capture_position in event.move_option.captures:
                captured = self.board[capture_position].piece
                if captured is not None and captured.player != self.player:
                    self._pending_capture_type = self._effective_type(captured)
                    break

    def _on_after_move(self, event: AfterMoveEvent):
        super()._on_after_move(event)
        if self._was_borrowed:
            self._borrowed_type = None
        elif self._pending_capture_type is not None:
            self._borrowed_type = self._pending_capture_type
        else:
            self._borrowed_type = None
        self._pending_capture_type = None
        self._was_borrowed = False

    def clone(self):
        return MimicPawn(
            self.player,
            self._direction,
            list(self.promotions.values()),
            self._moved_turns_ago,
            self._last_position,
            self._borrowed_type,
        )
