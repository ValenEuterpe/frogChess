from chessmaker.chess.base.position import Position
from chessmaker.chess.game_factory import create_game
from chessmaker.chess.pieces.knight import Knight as KnightPiece
from chessmaker.chess.pieces.mimic_pawn import MimicPawn


def find_option(piece, x, y):
    target = Position(x, y)
    for opt in piece.get_move_options():
        if opt.position == target:
            return opt
    return None


def move(board, x, y, tx, ty):
    piece = board[Position(x, y)].piece
    opt = find_option(piece, tx, ty)
    assert opt is not None, f"No move option from {(x,y)} to {(tx,ty)}"
    piece.move(opt)
    return piece


def main():
    game = create_game(frog_chess=True)
    board = game.board

    # Sanity: all pawns are MimicPawn
    for sq in board:
        from chessmaker.chess.pieces.pawn import Pawn
        if isinstance(sq.piece, Pawn):
            assert isinstance(sq.piece, MimicPawn), f"piece at {sq.position} not MimicPawn"

    # 1. e4 (white e2->e4)
    move(board, 4, 6, 4, 4)
    # 2. Nf6 (black g8->f6)
    move(board, 6, 0, 5, 2)
    # 3. e5 (white e4->e5)
    move(board, 4, 4, 4, 3)
    # 4. a6 (black a7->a6)
    move(board, 0, 1, 0, 2)
    # 5. exf6 (white e5 captures knight on f6)
    move(board, 4, 3, 5, 2)

    pawn = board[Position(5, 2)].piece
    print("Pawn on f6:", pawn, "borrowed_type:", pawn._borrowed_type)
    assert pawn._borrowed_type is KnightPiece, f"expected borrowed Knight, got {pawn._borrowed_type}"

    opts = pawn.get_move_options()
    opt_positions = sorted(o.position for o in opts)
    print("Move options from f6:", [(p.x, p.y) for p in opt_positions])

    # Knight L-moves from f6=(5,2): offsets
    expected = {(5 + dx, 2 + dy) for dx, dy in
                [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]}
    # filter to on-board & not friendly (let the engine decide); just assert shape matches knight set minus blocked
    got = {(p.x, p.y) for p in opt_positions}
    print("Expected knight targets:", sorted(expected))
    print("Got targets:", sorted(got))
    assert got == expected, f"knight-shape mismatch: got {got} expected {expected}"

    # The forward pawn square (f6 -> f5 = (5,3)) must NOT be a normal pawn move
    assert find_option(pawn, 5, 3) is None, "pawn still offers forward move while borrowed"
    print("\nPASS: MimicPawn borrows knight movement, normal pawn moves suppressed.")


if __name__ == "__main__":
    main()
