#ifndef BOARD_H
#define BOARD_H

#include "Move.h"
#include "Pawn.h"
#include "Knight.h"
#include "Bishop.h"
#include "Rook.h"
#include "Queen.h"
#include "King.h"
#include <string>
#include<vector>




struct BoardState
{
    char board[8][8] ;

    bool whiteTurn ;

    bool blackKingMoved ;
    bool whiteKingMoved ;
    
    bool whiteKingsideRookMoved;
    bool blackKingsideRookMoved;

    bool whiteQueensideRookMoved;
    bool blackQueensideRookMoved;

    int lastPawnRow;
    int lastPawnCol;
    bool lastMoveWasDoublePawn;
    int halfmoveClock;
    int fullmoveNumber;

    bool chess960;
    int whiteKingHomeCol;
    int blackKingHomeCol;
    int whiteKingsideRookCol;
    int whiteQueensideRookCol;
    int blackKingsideRookCol;
    int blackQueensideRookCol;
} ;
class Board {
private:
    char board[8][8];

    Pawn pawn;
    Knight knight;
    Bishop bishop;
    Rook rook;
    Queen queen;
    King king ;

    string getPieceSymbol(char piece);
    bool whiteTurn ;
    bool whiteKingMoved;
    bool blackKingMoved;

    bool whiteKingsideRookMoved;
    bool blackKingsideRookMoved;

    bool whiteQueensideRookMoved ;
    bool blackQueensideRookMoved ;

    // En Passant
    int lastPawnRow;
    int lastPawnCol;
    bool lastMoveWasDoublePawn;
    int halfmoveClock;
    int fullmoveNumber;

    bool chess960;
    int whiteKingHomeCol;
    int blackKingHomeCol;
    int whiteKingsideRookCol;
    int whiteQueensideRookCol;
    int blackKingsideRookCol;
    int blackQueensideRookCol;

    bool resolveCastlingMove(
        Move move,
        bool isWhiteTurn,
        bool& isKingside,
        int& homeRow,
        int& kingFromCol,
        int& rookFromCol,
        int& kingToCol,
        int& rookToCol
    ) const;
    bool executeCastling(Move move, bool updateFlags);

public:

    void initializeBoard();
    void displayBoard();
    void takeinput();
    void makeMove(Move move);
    void makeTemporaryMove(Move move);
    void makeNullMove();

    bool isValid(Move move);
    bool isLegalMove(Move move);
    bool isKinginCheck(bool whiteTurn) ;
    bool canKingEscape(bool whiteTurn) ;
    bool canRookSaveKing(bool whiteTurn) ;
    bool canBishopSaveKing(bool whiteTurn) ;
    bool canKnightSaveKing(bool whiteTurn) ;
    bool canQueenSaveKing(bool whiteTurn) ;
    bool canPawnSaveKing(bool whiteTurn) ;
    bool canSaveKing(bool whiteTurn) ;
    bool isCheckmate(bool whiteTurn) ;
    bool isStalemate(bool whiteTurn) ;
    bool hasLegalMoves(bool whiteTurn) ;
    bool isValidCastling(Move move, bool whiteTurn) ;
    void promotePawn(int row, int col);
    bool isValidEnPassant(Move move, bool whiteTurn);

    vector<Move> generateLegalMoves(bool whiteTurn);

    BoardState saveState();
    void restoreState(BoardState state);

    void clearBoard() ;
    void setPiece(int row , int col , char piece) ;

    char (*getBoard())[8];

    void printBoardForAI();
    void printLegalMovesForAI();

    bool getWhiteTurn();
    bool isChess960() const { return chess960; }
    bool isInsufficientMaterial();
    bool isFiftyMoveDraw();
    int getHalfmoveClock();
    string getPositionKey();
    string getFEN();
    bool loadFEN(const string& fen);

    
};




#endif