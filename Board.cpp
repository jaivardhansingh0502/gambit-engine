#include "Board.h"
#include "Evaluation.h"
#include <algorithm>
#include <iostream>
#include <cstdlib>
#include <string>
#include <sstream>
#include <cctype>



using namespace std;

const string RESET = "\033[0m";
const string LIGHT = "\033[48;5;255m";
const string DARK  = "\033[48;5;22m";

string Board::getPieceSymbol(char piece)
{
    switch(piece)
    {
        // White pieces
        case 'K': return "♔";
        case 'Q': return "♕";
        case 'R': return "♖";
        case 'B': return "♗";
        case 'N': return "♘";
        case 'P': return "♙";

        // Black pieces
        case 'k': return "♚";
        case 'q': return "♛";
        case 'r': return "♜";
        case 'b': return "♝";
        case 'n': return "♞";
        case 'p': return "♟";

        default: return " ";
    }
}

void Board :: initializeBoard()
{
    char whitepieces[8] = {'R', 'N', 'B', 'Q', 'K', 'B', 'N', 'R'};
    char blackpieces[8] = {'r', 'n', 'b', 'q', 'k', 'b', 'n', 'r'};

    for(int i = 0; i < 8; i++)
    {
        for(int j = 0; j < 8; j++)
        {
            if(i == 0)
                board[i][j] = blackpieces[j];

            else if(i == 7)
                board[i][j] = whitepieces[j];

            else if(i == 6)
                board[i][j] = 'P';

            else if(i == 1)
                board[i][j] = 'p';

            else
                board[i][j] = ' ';
        }
    }

    whiteTurn = true ;
    whiteKingMoved = false;
    blackKingMoved = false;
    whiteKingsideRookMoved = false;
    blackKingsideRookMoved = false;
    whiteQueensideRookMoved = false ;
    blackQueensideRookMoved = false ;

    lastPawnRow = -1;
    lastPawnCol = -1;
    lastMoveWasDoublePawn = false;
    halfmoveClock = 0;
    fullmoveNumber = 1;
    chess960 = false;
    whiteKingHomeCol = 4;
    blackKingHomeCol = 4;
    whiteKingsideRookCol = 7;
    whiteQueensideRookCol = 0;
    blackKingsideRookCol = 7;
    blackQueensideRookCol = 0;
}


void Board :: takeinput()
{
    string from;
    string to;

    cout << endl;
    cout << "Enter the move in the format 'e2 e4' : " << endl;

    cout << "Enter start position: ";
    cin >> from;

    cout << "Enter end position: ";
    cin >> to;
    cout << endl ;

    Move move(from, to);

    if(isValid(move))
    {
        makeMove(move);
    }

    else
    {
        cout << "Invalid move!" << endl;
    }
}


void Board::displayBoard()
{
    // const string RESET = "\033[0m";

    // // Board colors
    // const string LIGHT = "\033[48;5;255m";
    // const string DARK  = "\033[48;5;22m";

    // // Piece colors
    // const string WHITE_PIECE = "\033[38;5;16m";
    // const string BLACK_PIECE = "\033[38;5;255m";

    // cout << "\n";

    // // Column labels
    // cout << "       a       b       c       d       e       f       g       h\n";

    // // Top border
    // cout << "    +-------+-------+-------+-------+-------+-------+-------+-------+\n";

    // for(int i = 0; i < 8; i++)
    // {
    //     // Each chess square is 7 characters wide × 5 lines high
    //     for(int line = 0; line < 5; line++)
    //     {
    //         // Print rank number only in the middle
    //         if(line == 2)
    //         {
    //             cout << " " << 8 - i << "  ";
    //         }
    //         else
    //         {
    //             cout << "    ";
    //         }

    //         for(int j = 0; j < 8; j++)
    //         {
    //             // Choose square color
    //             string background;

    //             if((i + j) % 2 == 0)
    //             {
    //                 background = LIGHT;
    //             }
    //             else
    //             {
    //                 background = DARK;
    //             }

    //             char pieceChar = board[i][j];

    //             // Start background color
    //             cout << background;

    //             // Empty square
    //             if(pieceChar == ' ')
    //             {
    //                 cout << "       ";
    //             }
    //             else
    //             {
    //                 string piece = getPieceSymbol(pieceChar);

    //                 // White pieces
    //                 if(pieceChar >= 'A' && pieceChar <= 'Z')
    //                 {
    //                     if(line == 2)
    //                     {
    //                         cout << "   "
    //                              << WHITE_PIECE
    //                              << piece
    //                              << background
    //                              << "   ";
    //                     }
    //                     else
    //                     {
    //                         cout << "       ";
    //                     }
    //                 }

    //                 // Black pieces
    //                 else
    //                 {
    //                     if(line == 2)
    //                     {
    //                         cout << "   "
    //                              << BLACK_PIECE
    //                              << piece
    //                              << background
    //                              << "   ";
    //                     }
    //                     else
    //                     {
    //                         cout << "       ";
    //                     }
    //                 }
    //             }

    //             // Reset after the COMPLETE square
    //             cout << RESET;
    //         }

    //         cout << "\n";
    //     }

    //     // Separator between rows
    //     if(i != 7)
    //     {
    //         cout << "    +-------+-------+-------+-------+-------+-------+-------+-------+\n";
    //     }
    // }

    // // Bottom border
    // cout << "    +-------+-------+-------+-------+-------+-------+-------+-------+\n";

    // // Column labels
    // cout << "       a       b       c       d       e       f       g       h\n";

    // cout << "\n";

    cout << "\n";

    cout << "       a       b       c       d       e       f       g       h\n";

    cout << "    ┌───────┬───────┬───────┬───────┬───────┬───────┬───────┬───────┐\n";

    for(int i = 0; i < 8; i++)
    {
        // Top empty line
        cout << "    ";

        for(int j = 0; j < 8; j++)
        {
            cout << "│       ";
        }

        cout << "│\n";

        // Piece / empty space
        cout << " " << 8 - i << "  ";

        for(int j = 0; j < 8; j++)
        {
            cout << "│   ";

            if(board[i][j] == ' ')
                cout << " ";
            else
                cout << board[i][j];

            cout << "   ";
        }

        cout << "│\n";

        // Bottom empty line
        cout << "    ";

        for(int j = 0; j < 8; j++)
        {
            cout << "│       ";
        }

        cout << "│\n";

        // Horizontal separator
        if(i != 7)
        {
            cout << "    ├───────┼───────┼───────┼───────┼───────┼───────┼───────┼───────┤\n";
        }
    }

    // Bottom border
    cout << "    └───────┴───────┴───────┴───────┴───────┴───────┴───────┴───────┘\n";

    cout << "       a       b       c       d       e       f       g       h\n";

    cout << "\n";
}


    void Board :: makeMove(Move move)
    {
        int startRow = move.getStartRow();
        int startCol = move.getStartCol();

        int endRow = move.getEndRow();
        int endCol = move.getEndCol();

        char piece = board[startRow][startCol];


        // =========================
        // CASTLING (STANDARD & CHESS960)
        // =========================

        if(executeCastling(move, true))
        {
            return;
        }


        // =========================
        // EN PASSANT CAPTURE
        // =========================

        if(isValidEnPassant(move, whiteTurn))
        {
            board[endRow][endCol] = piece;
            board[startRow][startCol] = ' ';

            // Remove the pawn captured en passant
            board[lastPawnRow][lastPawnCol] = ' ';

            // En passant is only available for one move
            lastMoveWasDoublePawn = false;
            halfmoveClock = 0;
            if(!whiteTurn) fullmoveNumber++;

            whiteTurn = !whiteTurn;
            return;
        }


        // =========================
        // NORMAL MOVE
        // =========================

        char capturedPiece = board[endRow][endCol];
        board[endRow][endCol] = piece;
        board[startRow][startCol] = ' ';

        if(piece == 'P' || piece == 'p' || capturedPiece != ' ')
        {
            halfmoveClock = 0;
        }
        else
        {
            halfmoveClock++;
        }


        // =========================
        // UPDATE EN PASSANT HISTORY
        // =========================

        if(piece == 'P' && startRow - endRow == 2)
        {
            lastPawnRow = endRow;
            lastPawnCol = endCol;
            lastMoveWasDoublePawn = true;
        }
        else if(piece == 'p' && endRow - startRow == 2)
        {
            lastPawnRow = endRow;
            lastPawnCol = endCol;
            lastMoveWasDoublePawn = true;
        }
        else
        {
            lastMoveWasDoublePawn = false;
        }


        // =========================
        // PAWN PROMOTION
        // =========================

        if(piece == 'P' && endRow == 0)
        {

            char promotion = move.getPromotionPiece();


            if(promotion == ' ')
                promotion = 'Q';


            promotion = toupper(promotion);


            if(promotion != 'Q' &&
            promotion != 'R' &&
            promotion != 'B' &&
            promotion != 'N')
            {

                promotion = 'Q';

            }



            board[endRow][endCol] = promotion;


        }




        if(piece == 'p' && endRow == 7)
        {


            char promotion = move.getPromotionPiece();


            if(promotion == ' ')
                promotion = 'q';


            promotion = tolower(promotion);


            if(promotion != 'q' &&
            promotion != 'r' &&
            promotion != 'b' &&
            promotion != 'n')
            {


                promotion = 'q';


            }



            board[endRow][endCol] = promotion;


        }


        // =========================
        // MOVEMENT HISTORY
        // =========================

        if(piece == 'K')
        {
            whiteKingMoved = true;
        }

        if(piece == 'k')
        {
            blackKingMoved = true;
        }

        if(piece == 'R')
        {
            if(startRow == 7 && startCol == whiteKingsideRookCol)
            {
                whiteKingsideRookMoved = true;
            }

            if(startRow == 7 && startCol == whiteQueensideRookCol)
            {
                whiteQueensideRookMoved = true;
            }
        }

        if(piece == 'r')
        {
            if(startRow == 0 && startCol == blackKingsideRookCol)
            {
                blackKingsideRookMoved = true;
            }

            if(startRow == 0 && startCol == blackQueensideRookCol)
            {
                blackQueensideRookMoved = true;
            }
        }

        // Mark castling rook lost if captured on starting corner
        if(endRow == 7 && endCol == whiteKingsideRookCol) whiteKingsideRookMoved = true;
        if(endRow == 7 && endCol == whiteQueensideRookCol) whiteQueensideRookMoved = true;
        if(endRow == 0 && endCol == blackKingsideRookCol) blackKingsideRookMoved = true;
        if(endRow == 0 && endCol == blackQueensideRookCol) blackQueensideRookMoved = true;


        // =========================
        // CHANGE TURN
        // =========================

        if(!whiteTurn)
        {
            fullmoveNumber++;
        }

        whiteTurn = !whiteTurn;
    }



bool Board :: isValid(Move move)
{
    int startRow = move.getStartRow();
    int startCol = move.getStartCol();

    int endRow = move.getEndRow();
    int endCol = move.getEndCol();

    // Starting square empty
    if(board[startRow][startCol] == ' ')
    {
        return false;
    }

    char startPiece = board[startRow][startCol];
    char endPiece = board[endRow][endCol];

    // Agar white ki turn hai to vhi move kr skta hai :

    if(whiteTurn)
    {
        if(startPiece >= 'a' && startPiece <= 'z')
        {
            return false ;
        }
    }
    
    // BlackTurn me only black piece can move :

    else
    {
        if(startPiece >= 'A' && startPiece <= 'Z')
        {
            return false ;
        }
    }

    // Chess960 castling uses king-captures-own-rook notation; validate before self-capture check
    if((startPiece == 'K' || startPiece == 'k') && isValidCastling(move, whiteTurn))
    {
        return true;
    }

    // Cannot capture your own piece or either King
    if(endPiece != ' ')
    {
        if(endPiece == 'K' || endPiece == 'k')
        {
            return false;
        }

        // Black piece trying to capture black piece
        if(startPiece >= 'a' && startPiece <= 'z' &&
           endPiece >= 'a' && endPiece <= 'z')
        {
            return false;
        }

        // White piece trying to capture white piece
        if(startPiece >= 'A' && startPiece <= 'Z' &&
           endPiece >= 'A' && endPiece <= 'Z')
        {
            return false;
        }
    }


    // Pawn
    if(startPiece == 'P' || startPiece == 'p')
    {   

        if(isValidEnPassant(move, whiteTurn))
        {
            return true;
        }

        return pawn.isValidPawnMove(move, board);
    }


    // Knight
    if(startPiece == 'N' || startPiece == 'n')
    {
        return knight.isValidKnightMove(move, board);
    }


    // Bishop
    if(startPiece == 'B' || startPiece == 'b')
    {
        return bishop.isValidBishopMove(move, board);
    }


    // Rook
    if(startPiece == 'R' || startPiece == 'r')
    {
        return rook.isValidRookMove(move, board);
    }


    // Queen
    if(startPiece == 'Q' || startPiece == 'q')
    {
        return queen.isValidQueenMove(move, board);
    }

    // King 
    if(startPiece == 'K' || startPiece == 'k')
    {


        if(isValidCastling(move, whiteTurn))
        {
            return true;
        }


        return king.isValidKingMove(move, board);
    }

    return false;
}


    bool Board :: isKinginCheck(bool whiteTurn)
    {
       
        char king ;

        if(whiteTurn)
        {
            king = 'K' ;
        }

        else
        {
            king = 'k' ;
        }

        int kingRow = -1 ;
        int kingCol = -1 ;

        for(int i = 0 ;i < 8 ;i++)
        {
            for(int j = 0 ; j < 8 ;j++)
            {
                if(board[i][j] == king)
                {
                    kingRow = i ;
                    kingCol = j ;
                    break ;
                }
            }
            if(kingRow != -1)
            break;
        }

        // PAWN


        char opponentPiece ;

        if(whiteTurn)
        {
            opponentPiece = 'p' ;
        }

        else
        {
            opponentPiece = 'P' ;
        }

        for(int i = 0 ; i < 8 ;i++)
        {
            for(int j = 0 ; j < 8 ;j++)
            {
                if(board[i][j] == opponentPiece) 
                {
                    
                    if(whiteTurn)
                    {
                        if(i + 1 < 8)
                        {
                            
                            // Left Diagonal :

                            if( j-1 >= 0 && kingRow == i + 1 && kingCol == j-1)
                            {
                                return true ;
                            }

                            // Right Diagonal :

                            else if( j + 1 <8 && kingRow == i + 1 && kingCol == j+1)
                            {
                                return true ;
                            }
                        }
                    }

                    else 
                    {
                        if( i - 1 >= 0)
                        {

                            // Left Diagonal :

                            if(j-1 >= 0 && kingRow == i - 1 && kingCol == j-1)
                            {
                                return true ;
                            }

                            // Right Diagonal :

                            else if( j + 1 < 8 && kingRow == i - 1 && kingCol == j+1)
                            {
                                return true ;
                            }
                        }
                    }
                }
            }
        }


        // Knight :

        if(whiteTurn)
        {
            opponentPiece = 'n' ;
        }

        else
        {
            opponentPiece = 'N' ;
        }


        for(int i = 0 ; i < 8 ;i++)
        {
            for(int j = 0 ; j < 8 ; j++)
            {
                if(board[i][j] ==  opponentPiece)
                {
                    
                        // cosidering left + upward movement (2 step row ++ and 1 col --)
                        if( i + 2 < 8 && j - 1 >=0 && i + 2 == kingRow && j - 1 == kingCol)
                        {
                            return true ;
                        }

                        // Considering left + downward movement (2 step row -- and 1 step col --)
                        else if(i - 2 >=0 && j - 1 >=0 && i - 2 == kingRow && j - 1 == kingCol)
                        {
                            return true ;
                        }

                        // Considering right + upward movement (2 step row ++ and 1 step col ++)
                        else if( i + 2 < 8 && j + 1 < 8 && i + 2 == kingRow && j + 1 == kingCol)
                        {
                            return true ;
                        }

                        // Considering right + downward movement (2 step row -- and 1 step col ++)
                        else if(i - 2 >= 0 && j + 1 < 8 && i - 2 == kingRow && j + 1 == kingCol)
                        {
                            return true ;
                        }

                        // cosidering left + upward movement (1 step row ++ and 2 col --)
                        if( i + 1 < 8 && j - 2 >=0 && i + 1 == kingRow && j - 2 == kingCol)
                        {
                            return true ;
                        }

                        // Considering left + downward movement (1 step row -- and 2 step col --)
                        else if(i - 1 >=0 && j - 2 >=0 && i - 1 == kingRow && j - 2 == kingCol)
                        {
                            return true ;
                        }

                        // Considering right + upward movement (1 step row ++ and 2 step col ++)
                        else if( i + 1 < 8 && j + 2 < 8 && i + 1 == kingRow && j + 2 == kingCol)
                        {
                            return true ;
                        }

                        // Considering right + downward movement (1 step row -- and 2 step col ++)
                        else if(i - 1 >= 0 && j + 2 < 8 && i - 1 == kingRow && j + 2 == kingCol)
                        {
                            return true ;
                        }
                    
                }
            }
        }


        // Bishop 

        if(whiteTurn)
        {
            opponentPiece = 'b' ;
        }

        else 
        {
            opponentPiece = 'B' ;
        }

        for(int i = 0 ; i < 8 ; i++)
        
        {
            for(int j = 0 ; j < 8 ;j++)
            {
                if(board[i][j] == opponentPiece)
                {

                    // Left upwards diagonally 

                    int currentRow = i + 1;
                    int currentCol = j - 1;

                    while(currentRow < 8 && currentCol >= 0)
                    {
                        // King mil gaya
                        if(currentRow == kingRow && currentCol == kingCol)
                        {
                            return true;
                        }

                        // Koi piece mil gaya → Bishop block
                        if(board[currentRow][currentCol] != ' ')
                        {
                            break;
                        }

                        // Next diagonal square
                        currentRow++;
                        currentCol--;
                    }

                    // Left Downwards Diagonally

                    currentRow = i - 1 ;
                    currentCol = j - 1 ;

                    while(currentRow >= 0 && currentCol >= 0)
                    {
                        // King Found
                        if(currentRow == kingRow && currentCol == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Bishop block
                        if(board[currentRow][currentCol] != ' ')
                        {
                            break;
                        }

                        // Next diagonal square
                        currentRow--;
                        currentCol--;
                    }


                    // Right Downwards 

                    currentRow = i - 1 ;
                    currentCol = j + 1 ;

                    while(currentRow >= 0 && currentCol < 8)
                    {
                        // King Found
                        if(currentRow == kingRow && currentCol == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Bishop block
                        if(board[currentRow][currentCol] != ' ')
                        {
                            break;
                        }

                        // Next diagonal square
                        currentRow--;
                        currentCol++;
                    }

                    
                    // Right Upwards 

                    currentRow = i + 1 ;
                    currentCol = j + 1 ;

                    while(currentRow < 8 && currentCol < 8)
                    {
                        // King Found
                        if(currentRow == kingRow && currentCol == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Bishop block
                        if(board[currentRow][currentCol] != ' ')
                        {
                            break;
                        }

                        // Next diagonal square
                        currentRow++;
                        currentCol++;
                    }

                    
                }
            }
        }


        // Rook 

        if(whiteTurn)
        {
            opponentPiece = 'r' ;
        }

        else
        {
            opponentPiece = 'R' ;
        }


        for(int i = 0 ; i < 8 ; i++)
        {
            for(int j = 0 ; j < 8 ; j++)
            {
                if(board[i][j] == opponentPiece)
                {

                    int currentRow  ;
                    int currentCol ;

                    // Upward Moving 
                    
                    currentRow = i + 1 ;

                    while(currentRow < 8)
                    {
                        if(currentRow == kingRow && j == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Rook block
                        if(board[currentRow][j] != ' ')
                        {
                            break;
                        }

                        currentRow++ ;
                    }

                    // Downward Moving 

                    currentRow = i - 1 ;
                    

                    while(currentRow >= 0)
                    {
                        if(currentRow == kingRow && j == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Rook block
                        if(board[currentRow][j] != ' ')
                        {
                            break;
                        }

                        currentRow-- ;
                    }

                    // Left Movement 

                    currentCol = j - 1 ;
                    

                    while(currentCol >= 0)
                    {
                        if(i == kingRow && currentCol == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Rook block
                        if(board[i][currentCol] != ' ')
                        {
                            break;
                        }

                        currentCol-- ;
                    }


                    // Right Movement 

                    currentCol = j + 1 ;
                    

                    while(currentCol < 8)
                    {
                        if(i == kingRow && currentCol == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Rook block
                        if(board[i][currentCol] != ' ')
                        {
                            break;
                        }

                        currentCol++ ;
                    }
                }
            }
        }

        // Queen 

        if(whiteTurn)
        {
            opponentPiece = 'q' ;
        }

        else
        {
            opponentPiece = 'Q' ;
        }

        for(int i = 0 ; i < 8 ; i ++)
        {
            for(int j = 0 ; j < 8 ; j ++)
            {
                if(board[i][j] == opponentPiece)
                {
                    // Left upwards diagonally 

                    int currentRow = i + 1;
                    int currentCol = j - 1;

                    while(currentRow < 8 && currentCol >= 0)
                    {
                        // King mil gaya
                        if(currentRow == kingRow && currentCol == kingCol)
                        {
                            return true;
                        }

                        // Koi piece mil gaya → Bishop block
                        if(board[currentRow][currentCol] != ' ')
                        {
                            break;
                        }

                        // Next diagonal square
                        currentRow++;
                        currentCol--;
                    }

                    // Left Downwards Diagonally

                    currentRow = i - 1 ;
                    currentCol = j - 1 ;

                    while(currentRow >= 0 && currentCol >= 0)
                    {
                        // King Found
                        if(currentRow == kingRow && currentCol == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Bishop block
                        if(board[currentRow][currentCol] != ' ')
                        {
                            break;
                        }

                        // Next diagonal square
                        currentRow--;
                        currentCol--;
                    }


                    // Right Downwards 

                    currentRow = i - 1 ;
                    currentCol = j + 1 ;

                    while(currentRow >= 0 && currentCol < 8)
                    {
                        // King Found
                        if(currentRow == kingRow && currentCol == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Bishop block
                        if(board[currentRow][currentCol] != ' ')
                        {
                            break;
                        }

                        // Next diagonal square
                        currentRow--;
                        currentCol++;
                    }

                    
                    // Right Upwards 

                    currentRow = i + 1 ;
                    currentCol = j + 1 ;

                    while(currentRow < 8 && currentCol < 8)
                    {
                        // King Found
                        if(currentRow == kingRow && currentCol == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Bishop block
                        if(board[currentRow][currentCol] != ' ')
                        {
                            break;
                        }

                        // Next diagonal square
                        currentRow++;
                        currentCol++;
                    }

                    currentRow = i + 1 ;

                    while(currentRow < 8)
                    {
                        if(currentRow == kingRow && j == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Rook block
                        if(board[currentRow][j] != ' ')
                        {
                            break;
                        }

                        currentRow++ ;
                    }

                    // Downward Moving 

                    currentRow = i - 1 ;
                    

                    while(currentRow >= 0)
                    {
                        if(currentRow == kingRow && j == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Rook block
                        if(board[currentRow][j] != ' ')
                        {
                            break;
                        }

                        currentRow-- ;
                    }

                    // Left Movement 

                    currentCol = j - 1 ;
                    

                    while(currentCol >= 0)
                    {
                        if(i == kingRow && currentCol == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Rook block
                        if(board[i][currentCol] != ' ')
                        {
                            break;
                        }

                        currentCol-- ;
                    }


                    // Right Movement 

                    currentCol = j + 1 ;
                    

                    while(currentCol < 8)
                    {
                        if(i == kingRow && currentCol == kingCol)
                        {
                            return true;
                        }

                        // Different Piece → Rook block
                        if(board[i][currentCol] != ' ')
                        {
                            break;
                        }

                        currentCol++ ;
                    }

                }
            }
        }

        // King 

        if(whiteTurn)
        {
            opponentPiece = 'k' ;
        }

        else
        {
            opponentPiece = 'K' ;
        }


        for(int i = 0 ; i < 8 ; i++)
        {
            for(int j = 0 ; j < 8 ; j++)
            {

                if(board[i][j] == opponentPiece)
                {
                    if(i+1 == kingRow && j == kingCol)
                    {
                        return true ;
                    }

                    if(i == kingRow && j + 1 == kingCol)
                    {
                        return true ;
                    }

                    if(i + 1 == kingRow && j + 1 == kingCol)
                    {
                        return true ;
                    }

                    if(i-1 == kingRow && j == kingCol)
                    {
                        return true ;
                    }

                    if(i == kingRow && j - 1 == kingCol)
                    {
                        return true ;
                    }

                    if(i + 1 == kingRow && j - 1 == kingCol)
                    {
                        return true ;
                    }

                    if(i - 1 == kingRow && j + 1 == kingCol)
                    {
                        return true ;
                    }

                    if( i - 1 == kingRow && j - 1 == kingCol)
                    {
                        return true ;
                    }
                }
            }
        }
        return false;
    }

    bool Board ::canKingEscape(bool whiteTurn)
    {
        char king ; 

        if(whiteTurn)
        {
            king = 'K' ;
        }
        
        else
        {
            king = 'k' ;
        }

        int kingRow = -1 ;
        int kingCol = -1 ;


        for(int i = 0 ; i < 8 ; i ++)
        {
            for(int j = 0 ; j < 8 ; j++ )
            {
                if(board[i][j] == king)
                {
                    kingRow = i ; 
                    kingCol = j ;
                    break ;
                }
            }
        }

        for(int rowChange = -1 ; rowChange <= 1 ; rowChange++)
        {
            for(int colChange = -1 ; colChange <= 1 ; colChange++)
            {

                // Current Position of King :
                if(rowChange == 0 && colChange == 0) 
                {
                    continue ;
                }


                // Declare new row and new col for further use :
                int newRow = kingRow + rowChange ;
                int newCol = kingCol + colChange ;


                // Outside Board Check :
                if(newRow < 0 || newRow >= 8 || newCol < 0 || newCol >= 8)
                {
                    continue ;
                }
                


                if(whiteTurn)
                {
                    if(board[newRow][newCol] >= 'A' &&
                    board[newRow][newCol] <= 'Z')
                        continue;
                }
                else
                {
                    if(board[newRow][newCol] >= 'a' &&
                    board[newRow][newCol] <= 'z')
                        continue;
                }


                char destination = board[newRow][newCol];

                    // Temporary move
                    board[kingRow][kingCol] = ' ';
                    board[newRow][newCol] = king;

                    // Check the NEW board position
                    bool stillInCheck = isKinginCheck(whiteTurn);

                    // Undo temporary move
                    board[kingRow][kingCol] = king;
                    board[newRow][newCol] = destination;

                    // Safe square found
                    if(!stillInCheck)
                        return true;
            }
        }
        return false ;
    }

    bool Board :: canRookSaveKing(bool whiteTurn)
    {
        char rook ;
        char king ;

        if(whiteTurn)
        {
            rook = 'R' ;
            king = 'K' ;
        }

        else
        {
            rook = 'r' ;
            king = 'k' ;
        }

        for(int i = 0 ; i < 8 ; i ++)
        {
            for(int j = 0 ; j < 8 ; j ++)
            {
                if(board[i][j] == rook)
                {
                    for(int rowChange = -7 ; rowChange < 8 ; rowChange++)
                    {
                        for(int colChange = -7 ; colChange < 8 ; colChange++)
                        {

                            // Same Square :
                            if(rowChange == 0 && colChange == 0)
                            {
                                continue ;
                            }


                            // Rook Can not move diagonally :
                            if(rowChange != 0 && colChange != 0)
                            {
                                continue ;
                            }


                            int newRow = i + rowChange ;
                            int newCol = j + colChange ;


                            // Boundary check
                            if(newRow < 0 || newRow >= 8 ||
                            newCol < 0 || newCol >= 8)
                            {
                                continue;
                            }


                            // Right Move : 
                            int currentRow = i ; 
                            int currentCol = j + 1 ; 

                            while(currentCol < 8)
                            {
                                
                                // Empty Space : 
                                if(board[currentRow][currentCol] == ' ')
                                {
                                    
                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }

                                }

                                else
                                {

                                    // White Turn and Black Piece in Between : 
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {

                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // Koi bhi aur piece mil gaya to ye case Fail hai ;
                                    break ;
                                }

                                currentCol ++ ;
                            }





                            // left Move : 
                            currentRow = i ; 
                            currentCol = j - 1 ; 

                            while(currentCol >= 0)
                            {
                                
                                // Empty Space : 
                                if(board[currentRow][currentCol] == ' ')
                                {
                                    
                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }

                                }

                                else
                                {

                                    // White Turn and Black Piece in Between : 
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {

                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // Koi bhi aur piece mil gaya to ye case Fail hai ;
                                    break ;
                                }

                                currentCol -- ;
                            }





                            // Up Move : 
                            currentRow = i + 1; 
                            currentCol = j ; 

                            while(currentRow < 8)
                            {
                                
                                // Empty Space : 
                                if(board[currentRow][currentCol] == ' ')
                                {
                                    
                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }

                                }

                                else
                                {

                                    // White Turn and Black Piece in Between : 
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {

                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // Koi bhi aur piece mil gaya to ye case Fail hai ;
                                    break ;
                                }

                                currentRow ++ ;
                            }




                            // Down Move : 
                            currentRow = i - 1; 
                            currentCol = j ; 

                            while(currentRow >= 0)
                            {
                                
                                // Empty Space : 
                                if(board[currentRow][currentCol] == ' ')
                                {
                                    
                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }

                                }

                                else
                                {

                                    // White Turn and Black Piece in Between : 
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {

                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // Koi bhi aur piece mil gaya to ye case Fail hai ;
                                    break ;
                                }

                                currentRow -- ;
                            }
                        }
                    }
                }
            }
        }

        return false ;
    }



    bool Board :: canBishopSaveKing(bool whiteTurn)
    {
        char bishop ;
        char king ;

        if(whiteTurn)
        {
            bishop = 'B' ;
            king = 'K' ;
        }

        else
        {
            bishop = 'b' ;
            king = 'k' ;
        }

        for(int i = 0 ; i < 8 ; i++)
        {
            for(int j = 0 ; j < 8 ; j++)
            {
                if(board[i][j] == bishop)
                {
                    for(int rowChange = -7 ; rowChange < 8 ; rowChange++)
                    {
                        for(int colChange = -7 ; colChange < 8 ; colChange++)
                        {
                            
                            // If rowdiff and coldiff not equal skip 
                            if( abs(rowChange) != abs(colChange) )
                            {
                                continue ;
                            }

                            // Same Square :
                            if(rowChange == 0 && colChange == 0)
                            {
                                continue ;
                            }

                            int newRow = i + rowChange;
                            int newCol = j + colChange;

                            // Boundary
                            if(newRow < 0 || newRow >= 8 ||
                            newCol < 0 || newCol >= 8)
                            {
                                continue;
                            }

                            // Right Upside Diagonal ;

                            int currentRow = i + 1 ;
                            int currentCol = j + 1 ;

                            while(currentRow < 8 && currentCol < 8)
                            {
                                
                                // Empty Space ;
                                if(board[currentRow][currentCol] == ' ')
                                {
                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }
                                }

                                else
                                {
                                    // White Turn and Black Piece in Between :
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {
                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // If any other move then break the loop 
                                    break ;
                                }

                                currentCol ++ ;
                                currentRow ++ ;
                            }


                            
                            // Right Downside Diagonal ;

                            currentRow = i - 1 ;
                            currentCol = j + 1 ;

                            while(currentRow >= 0 && currentCol < 8)
                            {
                                
                                // Empty Space ;
                                if(board[currentRow][currentCol] == ' ')
                                {
                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }
                                }

                                else
                                {
                                    // White Turn and Black Piece in Between :
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {
                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // If any other move then break the loop 
                                    break ;
                                }

                                currentCol ++ ;
                                currentRow -- ;
                            }



                            // Left Downside Diagonal ;

                            currentRow = i - 1 ;
                            currentCol = j - 1 ;

                            while(currentRow >= 0 && currentCol >= 0)
                            {
                                
                                // Empty Space ;
                                if(board[currentRow][currentCol] == ' ')
                                {
                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }
                                }

                                else
                                {
                                    // White Turn and Black Piece in Between :
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {
                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // If any other move then break the loop 
                                    break ;
                                }

                                currentCol -- ;
                                currentRow -- ;
                            }



                            // left Upside Diagonal ;

                            currentRow = i + 1 ;
                            currentCol = j - 1 ;

                            while(currentRow < 8 && currentCol >= 0)
                            {
                                
                                // Empty Space ;
                                if(board[currentRow][currentCol] == ' ')
                                {
                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }
                                }

                                else
                                {
                                    // White Turn and Black Piece in Between :
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {
                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // If any other move then break the loop 
                                    break ;
                                }

                                currentCol -- ;
                                currentRow ++ ;
                            }
                        }
                    }
                }
            }
        }

        return false ;
    }


    bool Board :: canKnightSaveKing(bool whiteTurn)
    { 

        char knight ; 
         
        if(whiteTurn) 
        { 
            knight = 'N' ; 
        } 
 
        else 
        { 
            knight = 'n' ; 
        } 
 
         
        for(int i = 0 ; i < 8 ; i ++) 
        { 
            for(int j = 0 ; j < 8 ; j ++) 
            { 
                if(board[i][j] == knight) 
                { 
                 
                    for(int rowChange = -2 ; rowChange <= 2 ; rowChange++)  
                    { 
                        for(int colChange = -2 ; colChange <= 2 ; colChange++) 
                        { 
                         
                            // ColChange can not be equal to rowChange  
                            if(abs(colChange) + abs(rowChange) != 3) 
                            { 
                                continue ; 
                            } 
 
                            // Actual Square 
                            if(rowChange == 0 && colChange == 0) 
                            { 
                                continue ; 
                            } 
 
                            int newRow = i + rowChange ; 
                            int newCol = j + colChange ; 
 
                            if(newRow < 0 || newRow >= 8 || 
                               newCol < 0 || newCol >= 8) 
                            { 
                                continue ; 
                            } 
 
                            Move move(i , j , newRow , newCol) ; 
 
                            if(!isValid(move)) 
                            { 
                                continue ; 
                            } 
 
                            BoardState state = saveState() ; 
 
                            makeTemporaryMove(move) ; 
 
                            bool stillInCheck = isKinginCheck(whiteTurn) ; 
 
                            restoreState(state) ; 
 
                            if(!stillInCheck) 
                            { 
                                return true ; 
                            } 
                        } 
                    } 
                } 
            } 
        } 
 
        return false ; 
    }


    bool Board :: canQueenSaveKing(bool whiteTurn)
    {


        char queen ;
        char king ;

        if(whiteTurn)
        {
            queen = 'Q' ;
        }

        else
        {
            queen = 'q' ;
        }


        for(int i = 0 ; i < 8 ; i ++)
        {
            for(int j = 0 ; j < 8 ; j ++)
            {

                if(board[i][j] == queen)
                {

                    for(int rowChange = -7 ; rowChange < 8 ; rowChange++)
                    {
                        for(int colChange = -7 ; colChange < 8 ; colChange++)
                        {


                        // Same square
                        if(rowChange == 0 && colChange == 0)
                        {
                            continue;
                        }


                        // Queen moves like Rook OR Bishop
                        if(rowChange != 0 && colChange != 0 &&
                        abs(rowChange) != abs(colChange))
                        {
                            continue;
                        }


                        int newRow = i + rowChange;
                        int newCol = j + colChange;


                        // Boundary
                        if(newRow < 0 || newRow >= 8 ||
                        newCol < 0 || newCol >= 8)
                        {
                            continue;
                        }

                        // Now this is a valid Queen destination


                        // Rook Part : 


                        // Right Move : 
                            int currentRow = i ; 
                            int currentCol = j + 1 ; 

                            while(currentCol < 8)
                            {
                                
                                // Empty Space : 
                                if(board[currentRow][currentCol] == ' ')
                                {
                                    
                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }

                                }

                                else
                                {

                                    // White Turn and Black Piece in Between : 
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {

                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // Koi bhi aur piece mil gaya to ye case Fail hai ;
                                    break ;
                                }

                                currentCol ++ ;
                            }





                             // left Move : 
                            currentRow = i ; 
                            currentCol = j - 1 ; 

                            while(currentCol >= 0)
                            {
                                
                                // Empty Space : 
                                if(board[currentRow][currentCol] == ' ')
                                {
                                    
                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }

                                }

                                else
                                {

                                    // White Turn and Black Piece in Between : 
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {

                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // Koi bhi aur piece mil gaya to ye case Fail hai ;
                                    break ;
                                }

                                currentCol -- ;
                            }





                             // Up Move : 
                            currentRow = i + 1; 
                            currentCol = j ; 

                            while(currentRow < 8)
                            {
                                
                                // Empty Space : 
                                if(board[currentRow][currentCol] == ' ')
                                {
                                    
                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }

                                }

                                else
                                {

                                    // White Turn and Black Piece in Between : 
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {

                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // Koi bhi aur piece mil gaya to ye case Fail hai ;
                                    break ;
                                }

                                currentRow ++ ;
                            }




                             // Down Move : 
                            currentRow = i - 1; 
                            currentCol = j ; 

                            while(currentRow >= 0)
                            {
                                
                                // Empty Space : 
                                if(board[currentRow][currentCol] == ' ')
                                {
                                    
                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }

                                }

                                else
                                {

                                    // White Turn and Black Piece in Between : 
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {

                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // Koi bhi aur piece mil gaya to ye case Fail hai ;
                                    break ;
                                }

                                currentRow -- ;
                            }


                            // Bishop Part


                            // Right Upside Diagonal ;

                            currentRow = i + 1 ;
                            currentCol = j + 1 ;

                            while(currentRow < 8 && currentCol < 8)
                            {
                                
                                // Empty Space ;
                                if(board[currentRow][currentCol] == ' ')
                                {

                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }
                                }

                                else
                                {

                                    // White Turn and Black Piece in Between : 
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {

                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // If any other move then break the loop 
                                    break ;
                                }

                                currentCol ++ ;
                                currentRow ++ ;
                            }


                            
                            // Right Downside Diagonal ;

                            currentRow = i - 1 ;
                            currentCol = j + 1 ;

                            while(currentRow >= 0 && currentCol < 8)
                            {
                                
                                // Empty Space ;
                                if(board[currentRow][currentCol] == ' ')
                                {

                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }
                                }

                                else
                                {

                                    // White Turn and Black Piece in Between : 
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {

                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // If any other move then break the loop 
                                    break ;
                                }

                                currentCol ++ ;
                                currentRow -- ;
                            }



                            // Left Downside Diagonal ;

                            currentRow = i - 1 ;
                            currentCol = j - 1 ;

                            while(currentRow >= 0 && currentCol >= 0)
                            {
                                
                                // Empty Space ;
                                if(board[currentRow][currentCol] == ' ')
                                {

                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }
                                }

                                else
                                {

                                    // White Turn and Black Piece in Between : 
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {

                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // If any other move then break the loop 
                                    break ;
                                }

                                currentCol -- ;
                                currentRow -- ;
                            }



                            // left Upside Diagonal ;

                            currentRow = i + 1 ;
                            currentCol = j - 1 ;

                            while(currentRow < 8 && currentCol >= 0)
                            {
                                
                                // Empty Space ;
                                if(board[currentRow][currentCol] == ' ')
                                {

                                    Move move(i , j , currentRow , currentCol) ;

                                    if(isValid(move))
                                    {
                                        BoardState state = saveState();

                                        makeTemporaryMove(move);

                                        bool stillInCheck = isKinginCheck(whiteTurn);

                                        restoreState(state);

                                        if(!stillInCheck)
                                        {
                                            return true ;
                                        }
                                    }
                                }

                                else
                                {

                                    // White Turn and Black Piece in Between : 
                                    
                                    if ((whiteTurn && board[currentRow][currentCol] >= 'a' &&
                                    board[currentRow][currentCol] <= 'z') ||
                                    (!whiteTurn && board[currentRow][currentCol] >= 'A' &&
                                    board[currentRow][currentCol] <= 'Z'))
                                    {

                                        Move move(i , j , currentRow , currentCol) ;

                                        if(isValid(move))
                                        {
                                            BoardState state = saveState();

                                            makeTemporaryMove(move);

                                            bool stillInCheck = isKinginCheck(whiteTurn);

                                            restoreState(state);

                                            if(!stillInCheck)
                                            {
                                                return true ;
                                            }
                                        }
                                    }

                                    // If any other move then break the loop 
                                    break ;
                                }

                                currentCol -- ;
                                currentRow ++ ;
                            }
                        }
                    }
                }
            }
        }

        return false ;
    }

    bool Board :: canPawnSaveKing(bool whiteTurn)
{
    char pawn;

    if(whiteTurn)
    {
        pawn = 'P';
    }
    else
    {
        pawn = 'p';
    }

    for(int i = 0; i < 8; i++)
    {
        for(int j = 0; j < 8; j++)
        {
            if(board[i][j] == pawn)
            {
                // =========================================
                // WHITE PAWN
                // =========================================

                if(whiteTurn)
                {
                    // One Square Forward

                    if(i - 1 >= 0 && board[i-1][j] == ' ')
                    {
                        Move move(i , j , i-1 , j) ;

                        if(isValid(move))
                        {
                            BoardState state = saveState();

                            makeTemporaryMove(move);

                            bool stillInCheck = isKinginCheck(whiteTurn);

                            restoreState(state);

                            if(!stillInCheck)
                            {
                                return true;
                            }
                        }
                    }


                    // Two Square Forward
                    // Only from starting position

                    if(i == 6)
                    {
                        if(board[i-1][j] == ' ' &&
                           board[i-2][j] == ' ')
                        {
                            Move move(i , j , i-2 , j) ;

                            if(isValid(move))
                            {
                                BoardState state = saveState();

                                makeTemporaryMove(move);

                                bool stillInCheck = isKinginCheck(whiteTurn);

                                restoreState(state);

                                if(!stillInCheck)
                                {
                                    return true;
                                }
                            }
                        }
                    }


                    // Diagonal Left Capture

                    if(i - 1 >= 0 && j - 1 >= 0)
                    {
                        if(board[i-1][j-1] >= 'a' &&
                           board[i-1][j-1] <= 'z')
                        {
                            Move move(i , j , i-1 , j-1) ;

                            if(isValid(move))
                            {
                                BoardState state = saveState();

                                makeTemporaryMove(move);

                                bool stillInCheck = isKinginCheck(whiteTurn);

                                restoreState(state);

                                if(!stillInCheck)
                                {
                                    return true;
                                }
                            }
                        }
                    }


                    // Diagonal Right Capture

                    if(i - 1 >= 0 && j + 1 < 8)
                    {
                        if(board[i-1][j+1] >= 'a' &&
                           board[i-1][j+1] <= 'z')
                        {
                            Move move(i , j , i-1 , j+1) ;

                            if(isValid(move))
                            {
                                BoardState state = saveState();

                                makeTemporaryMove(move);

                                bool stillInCheck = isKinginCheck(whiteTurn);

                                restoreState(state);

                                if(!stillInCheck)
                                {
                                    return true;
                                }
                            }
                        }
                    }
                }


                // =========================================
                // BLACK PAWN
                // =========================================

                else
                {
                    // One Square Forward

                    if(i + 1 < 8 && board[i+1][j] == ' ')
                    {
                        Move move(i , j , i+1 , j) ;

                        if(isValid(move))
                        {
                            BoardState state = saveState();

                            makeTemporaryMove(move);

                            bool stillInCheck = isKinginCheck(whiteTurn);

                            restoreState(state);

                            if(!stillInCheck)
                            {
                                return true;
                            }
                        }
                    }


                    // Two Square Forward
                    // Only from starting position

                    if(i == 1)
                    {
                        if(board[i+1][j] == ' ' &&
                           board[i+2][j] == ' ')
                        {
                            Move move(i , j , i+2 , j) ;

                            if(isValid(move))
                            {
                                BoardState state = saveState();

                                makeTemporaryMove(move);

                                bool stillInCheck = isKinginCheck(whiteTurn);

                                restoreState(state);

                                if(!stillInCheck)
                                {
                                    return true;
                                }
                            }
                        }
                    }


                    // Diagonal Left Capture

                    if(i + 1 < 8 && j - 1 >= 0)
                    {
                        if(board[i+1][j-1] >= 'A' &&
                           board[i+1][j-1] <= 'Z')
                        {
                            Move move(i , j , i+1 , j-1) ;

                            if(isValid(move))
                            {
                                BoardState state = saveState();

                                makeTemporaryMove(move);

                                bool stillInCheck = isKinginCheck(whiteTurn);

                                restoreState(state);

                                if(!stillInCheck)
                                {
                                    return true;
                                }
                            }
                        }
                    }


                    // Diagonal Right Capture

                    if(i + 1 < 8 && j + 1 < 8)
                    {
                        if(board[i+1][j+1] >= 'A' &&
                           board[i+1][j+1] <= 'Z')
                        {
                            Move move(i , j , i+1 , j+1) ;

                            if(isValid(move))
                            {
                                BoardState state = saveState();

                                makeTemporaryMove(move);

                                bool stillInCheck = isKinginCheck(whiteTurn);

                                restoreState(state);

                                if(!stillInCheck)
                                {
                                    return true;
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    return false;
}


bool Board::canSaveKing(bool whiteTurn)
{
    if(canKingEscape(whiteTurn))
        return true;

    if(canKnightSaveKing(whiteTurn))
        return true;

    if(canBishopSaveKing(whiteTurn))
        return true;

    if(canRookSaveKing(whiteTurn))
        return true;

    if(canQueenSaveKing(whiteTurn))
        return true;

    if(canPawnSaveKing(whiteTurn))
        return true;

    return false;
}


bool Board::isCheckmate(bool whiteTurn)
{
    if(!isKinginCheck(whiteTurn))
    {
        return false;
    }

    if(canSaveKing(whiteTurn))
    {
        return false;
    }

    return true;
}


bool Board :: hasLegalMoves(bool whiteTurn)
{
    for(int i = 0 ; i < 8 ; i ++)
    {
        for(int j = 0 ; j < 8 ; j ++)
        {
            char piece = board[i][j] ;

            // Empty Square
            if(piece == ' ')
            {
                continue ;
            }

            // White Piece
            if(whiteTurn){

                if(piece < 'A' || piece > 'Z')
                    continue;

            }

            // Black Piece
            else{

                if(piece < 'a' || piece > 'z')
                    continue;

            }

            // Consider all possible moves for this piece
            for(int newRow = 0 ; newRow < 8 ; newRow ++)
            {
                for(int newCol = 0 ; newCol < 8 ; newCol ++)
                {
                    char destination = board[newRow][newCol];

                    // Don't capture own piece (except Chess960 king-onto-rook castling)
                    bool isFriendly = (whiteTurn && destination >= 'A' && destination <= 'Z')
                        || (!whiteTurn && destination >= 'a' && destination <= 'z');
                    if(isFriendly)
                    {
                        bool potential960Castle = chess960
                            && (piece == (whiteTurn ? 'K' : 'k'))
                            && (destination == (whiteTurn ? 'R' : 'r'))
                            && (newRow == i);
                        if(!potential960Castle)
                            continue;
                    }

                    // Convert board position to chess notation
                    string from;
                    string to;

                    from += ('a' + j);
                    from += ('8' - i);

                    to += ('a' + newCol);
                    to += ('8' - newRow);
                    
                    Move move(from, to);

                    // Check Validity of Move
                    if(!isValid(move))
                    {
                        continue ;
                    }

                    if((piece == 'K' || piece == 'k') && isValidCastling(move, whiteTurn))
                    {
                        return true;
                    }

                    // Temporary Move

                    char capturedPiece = board[newRow][newCol];
                    board[newRow][newCol] = piece;  
                    
                    board[i][j] = ' ';

                     // Is king safe after the move?
                    bool illegal = isKinginCheck(whiteTurn);

                    // Undo the move
                    board[i][j] = piece;
                    board[newRow][newCol] = capturedPiece;

                    if(!illegal)
                        return true;

                }
            }
        }
    }

    return false ;
}

bool Board::isStalemate(bool whiteTurn)
{
    if(isKinginCheck(whiteTurn))
        return false;

    if(hasLegalMoves(whiteTurn))
        return false;

    return true;
}


bool Board :: resolveCastlingMove(
    Move move,
    bool isWhiteTurn,
    bool& isKingside,
    int& homeRow,
    int& kingFromCol,
    int& rookFromCol,
    int& kingToCol,
    int& rookToCol
) const
{
    homeRow = isWhiteTurn ? 7 : 0;
    kingFromCol = isWhiteTurn ? whiteKingHomeCol : blackKingHomeCol;
    int ksRook = isWhiteTurn ? whiteKingsideRookCol : blackKingsideRookCol;
    int qsRook = isWhiteTurn ? whiteQueensideRookCol : blackQueensideRookCol;

    if(move.getStartRow() != homeRow || move.getStartCol() != kingFromCol || move.getEndRow() != homeRow)
    {
        return false;
    }

    char expectedKing = isWhiteTurn ? 'K' : 'k';
    if(board[homeRow][kingFromCol] != expectedKing)
    {
        return false;
    }

    int endCol = move.getEndCol();
    if(!chess960)
    {
        if(endCol == 6 && ksRook >= 0)
        {
            isKingside = true;
            rookFromCol = ksRook;
            kingToCol = 6;
            rookToCol = 5;
            return true;
        }
        if(endCol == 2 && qsRook >= 0)
        {
            isKingside = false;
            rookFromCol = qsRook;
            kingToCol = 2;
            rookToCol = 3;
            return true;
        }
        return false;
    }

    if(ksRook >= 0 && endCol == ksRook)
    {
        isKingside = true;
        rookFromCol = ksRook;
        kingToCol = 6;
        rookToCol = 5;
        return true;
    }
    if(qsRook >= 0 && endCol == qsRook)
    {
        isKingside = false;
        rookFromCol = qsRook;
        kingToCol = 2;
        rookToCol = 3;
        return true;
    }
    return false;
}


bool Board :: executeCastling(Move move, bool updateFlags)
{
    bool isWhiteTurn = whiteTurn;
    bool isKingside = false;
    int homeRow = 0, kingFromCol = 0, rookFromCol = 0, kingToCol = 0, rookToCol = 0;

    if(!resolveCastlingMove(move, isWhiteTurn, isKingside, homeRow, kingFromCol, rookFromCol, kingToCol, rookToCol))
    {
        return false;
    }

    char expectedKing = isWhiteTurn ? 'K' : 'k';
    char expectedRook = isWhiteTurn ? 'R' : 'r';
    if(board[homeRow][kingFromCol] != expectedKing || board[homeRow][rookFromCol] != expectedRook)
    {
        return false;
    }

    board[homeRow][kingFromCol] = ' ';
    board[homeRow][rookFromCol] = ' ';
    board[homeRow][kingToCol] = expectedKing;
    board[homeRow][rookToCol] = expectedRook;

    if(updateFlags)
    {
        if(isWhiteTurn)
        {
            whiteKingMoved = true;
            if(isKingside) whiteKingsideRookMoved = true;
            else whiteQueensideRookMoved = true;
        }
        else
        {
            blackKingMoved = true;
            if(isKingside) blackKingsideRookMoved = true;
            else blackQueensideRookMoved = true;
            fullmoveNumber++;
        }
        lastMoveWasDoublePawn = false;
        halfmoveClock++;
        whiteTurn = !whiteTurn;
    }

    return true;
}


bool Board :: isValidCastling(Move move , bool isWhiteTurn)
{
    bool isKingside = false;
    int homeRow = 0, kingFromCol = 0, rookFromCol = 0, kingToCol = 0, rookToCol = 0;

    if(!resolveCastlingMove(move, isWhiteTurn, isKingside, homeRow, kingFromCol, rookFromCol, kingToCol, rookToCol))
    {
        return false;
    }

    bool kingMoved = isWhiteTurn ? whiteKingMoved : blackKingMoved;
    bool rookMoved = isWhiteTurn
        ? (isKingside ? whiteKingsideRookMoved : whiteQueensideRookMoved)
        : (isKingside ? blackKingsideRookMoved : blackQueensideRookMoved);
    if(kingMoved || rookMoved)
    {
        return false;
    }

    char expectedKing = isWhiteTurn ? 'K' : 'k';
    char expectedRook = isWhiteTurn ? 'R' : 'r';
    if(board[homeRow][kingFromCol] != expectedKing || board[homeRow][rookFromCol] != expectedRook)
    {
        return false;
    }

    int lo = min(min(kingFromCol, kingToCol), min(rookFromCol, rookToCol));
    int hi = max(max(kingFromCol, kingToCol), max(rookFromCol, rookToCol));
    for(int c = lo; c <= hi; c++)
    {
        if(c == kingFromCol || c == rookFromCol) continue;
        bool inKingPath = (c >= min(kingFromCol, kingToCol) && c <= max(kingFromCol, kingToCol));
        bool inRookPath = (c >= min(rookFromCol, rookToCol) && c <= max(rookFromCol, rookToCol));
        if((inKingPath || inRookPath) && board[homeRow][c] != ' ')
        {
            return false;
        }
    }

    if(isKinginCheck(isWhiteTurn))
    {
        return false;
    }

    // Check every intermediate and destination king square with castling rook vacated
    board[homeRow][kingFromCol] = ' ';
    board[homeRow][rookFromCol] = ' ';
    bool safe = true;
    if(kingToCol != kingFromCol)
    {
        int step = (kingToCol > kingFromCol) ? 1 : -1;
        for(int c = kingFromCol + step; ; c += step)
        {
            char prevPiece = board[homeRow][c];
            board[homeRow][c] = expectedKing;
            bool attacked = isKinginCheck(isWhiteTurn);
            board[homeRow][c] = prevPiece;
            if(attacked)
            {
                safe = false;
                break;
            }
            if(c == kingToCol) break;
        }
    }
    else
    {
        board[homeRow][kingToCol] = expectedKing;
        if(isKinginCheck(isWhiteTurn)) safe = false;
        board[homeRow][kingToCol] = ' ';
    }
    board[homeRow][kingFromCol] = expectedKing;
    board[homeRow][rookFromCol] = expectedRook;

    return safe;
}


void Board :: promotePawn(int row , int col)
{

    char piece ;

    cout<<"Promote Pawn to Piece : " ;
    cin>> piece ;

    // White :

    if(piece == 'Q' || piece == 'R' || piece == 'B' || piece == 'N')
    {
        board[row][col] = piece ;
    }

    // Black :

    else if( piece == 'q' || piece == 'r' || piece == 'b' || piece == 'n')
    {
        board[row][col] = piece ;
    }

    else
    {
        cout << "Invalid choice! Promoting to Queen." << endl;

        if(board[row][col] == 'P')
        {
            board[row][col] = 'Q';
        }
        else
        {
            board[row][col] = 'q';
        }

    }

}

bool Board::isValidEnPassant(Move move, bool whiteTurn)
{
    int startRow = move.getStartRow();
    int startCol = move.getStartCol();

    int endRow = move.getEndRow();
    int endCol = move.getEndCol();

    // En passant is only possible immediately
    // after the opponent makes a two-square pawn move.
    if(!lastMoveWasDoublePawn)
    {
        return false;
    }

    // Destination square must be empty
    if(board[endRow][endCol] != ' ')
    {
        return false;
    }


    // =========================
    // WHITE EN PASSANT
    // =========================

    if(whiteTurn)
    {
        // White pawn must be on the 5th rank
        // Array row = 3
        if(board[startRow][startCol] != 'P')
        {
            return false;
        }

        if(startRow != 3)
        {
            return false;
        }

        // White moves one row upward and one column sideways
        if(endRow != startRow - 1 ||
           abs(endCol - startCol) != 1)
        {
            return false;
        }

        // The pawn that moved two squares must be
        // directly beside our pawn.
        if(lastPawnRow != startRow ||
           lastPawnCol != endCol)
        {
            return false;
        }

        // That pawn must actually be a black pawn.
        if(board[lastPawnRow][lastPawnCol] != 'p')
        {
            return false;
        }

        return true;
    }


    // =========================
    // BLACK EN PASSANT
    // =========================

    else
    {
        // Black pawn must be on the 4th rank
        // Array row = 4
        if(board[startRow][startCol] != 'p')
        {
            return false;
        }

        if(startRow != 4)
        {
            return false;
        }

        // Black moves one row downward and one column sideways
        if(endRow != startRow + 1 ||
           abs(endCol - startCol) != 1)
        {
            return false;
        }

        // The pawn that moved two squares must be
        // directly beside our pawn.
        if(lastPawnRow != startRow ||
           lastPawnCol != endCol)
        {
            return false;
        }

        // That pawn must actually be a white pawn.
        if(board[lastPawnRow][lastPawnCol] != 'P')
        {
            return false;
        }

        return true;
    }
    
}


BoardState Board :: saveState()
{

    BoardState state ;
    for(int i = 0 ; i < 8 ; i++){
        for(int j = 0 ; j < 8 ; j++){

            state.board[i][j] = board[i][j] ;
        }
    }

    state.whiteTurn = whiteTurn ;

    state.whiteKingMoved = whiteKingMoved ;
    state.blackKingMoved = blackKingMoved ;

    state.whiteKingsideRookMoved = whiteKingsideRookMoved;
    state.blackKingsideRookMoved = blackKingsideRookMoved;

    state.whiteQueensideRookMoved = whiteQueensideRookMoved;
    state.blackQueensideRookMoved = blackQueensideRookMoved;

    state.lastPawnRow = lastPawnRow ;
    state.lastPawnCol = lastPawnCol ;
    state.lastMoveWasDoublePawn = lastMoveWasDoublePawn ;
    state.halfmoveClock = halfmoveClock;
    state.fullmoveNumber = fullmoveNumber;

    state.chess960 = chess960;
    state.whiteKingHomeCol = whiteKingHomeCol;
    state.blackKingHomeCol = blackKingHomeCol;
    state.whiteKingsideRookCol = whiteKingsideRookCol;
    state.whiteQueensideRookCol = whiteQueensideRookCol;
    state.blackKingsideRookCol = blackKingsideRookCol;
    state.blackQueensideRookCol = blackQueensideRookCol;

    return state ;

}

void Board :: restoreState(BoardState state) 
{

    for(int i = 0 ; i < 8 ; i ++)
    {
        for(int j = 0 ; j < 8 ; j ++)
        {
            board[i][j] = state.board[i][j] ; 
        }
    }

    whiteTurn = state.whiteTurn ;

    whiteKingMoved = state.whiteKingMoved;
    blackKingMoved = state.blackKingMoved;

    whiteKingsideRookMoved = state.whiteKingsideRookMoved;
    blackKingsideRookMoved = state.blackKingsideRookMoved;

    whiteQueensideRookMoved = state.whiteQueensideRookMoved;
    blackQueensideRookMoved = state.blackQueensideRookMoved;

    lastPawnRow = state.lastPawnRow;
    lastPawnCol = state.lastPawnCol;
    lastMoveWasDoublePawn = state.lastMoveWasDoublePawn;
    halfmoveClock = state.halfmoveClock;
    fullmoveNumber = state.fullmoveNumber;

    chess960 = state.chess960;
    whiteKingHomeCol = state.whiteKingHomeCol;
    blackKingHomeCol = state.blackKingHomeCol;
    whiteKingsideRookCol = state.whiteKingsideRookCol;
    whiteQueensideRookCol = state.whiteQueensideRookCol;
    blackKingsideRookCol = state.blackKingsideRookCol;
    blackQueensideRookCol = state.blackQueensideRookCol;
}

void Board::makeNullMove()
{
    lastPawnRow = -1;
    lastPawnCol = -1;
    lastMoveWasDoublePawn = false;
    whiteTurn = !whiteTurn;
}


void Board::makeTemporaryMove(Move move)
{
    int startRow = move.getStartRow();
    int startCol = move.getStartCol();

    int endRow = move.getEndRow();
    int endCol = move.getEndCol();

    char piece = board[startRow][startCol];

   
    // CASTLING (STANDARD & CHESS960)
    if(executeCastling(move, false))
    {
        return;
    }

    
    // EN PASSANT
    

    if(isValidEnPassant(move, whiteTurn))
    {
        board[endRow][endCol] = piece;
        board[startRow][startCol] = ' ';

        board[lastPawnRow][lastPawnCol] = ' ';

        return;
    }


    // NORMAL MOVE
    

    board[endRow][endCol] = piece;
    board[startRow][startCol] = ' ';

    
    // PROMOTION
    

    char promotion = move.getPromotionPiece();

    if(promotion != ' ')
    {
        board[endRow][endCol] = promotion;
    }
}





vector<Move> Board::generateLegalMoves(bool WhiteTurn)
{


    this->whiteTurn = WhiteTurn;



    vector<Move> legalMoves;


    for(int i = 0; i < 8; i++)
    {


        for(int j = 0; j < 8; j++)
        {


            char piece = board[i][j];



            if(piece == ' ')
                continue;



            if(WhiteTurn && islower(piece))
                continue;



            if(!WhiteTurn && isupper(piece))
                continue;

                
            for(int endRow = 0; endRow < 8; endRow++)
            {


                for(int endCol = 0; endCol < 8; endCol++)
                {

                    
                    Move move(i, j, endRow, endCol);

                    if(!isValid(move))
                        continue;

                    char destPiece = board[endRow][endCol];
                    if(destPiece == 'K' || destPiece == 'k')
                        continue;

                    bool isPromotion =
                        (piece == 'P' && endRow == 0) ||
                        (piece == 'p' && endRow == 7);


                        
                    if(isPromotion)
                    {


                        char promotions[4] =
                        {


                            WhiteTurn ? 'Q' : 'q',
                            WhiteTurn ? 'R' : 'r',
                            WhiteTurn ? 'B' : 'b',
                            WhiteTurn ? 'N' : 'n'


                        };



                        for(char promotion : promotions)
                        {


                            Move promotionMove(
                                i, j, endRow, endCol, promotion
                            );



                            BoardState state = saveState();



                            makeTemporaryMove(promotionMove);



                            if(!isKinginCheck(WhiteTurn))
                            {
                                legalMoves.push_back(promotionMove);
                            }



                            restoreState(state);
                        }

                    }

                    


                    else

                    {


                        BoardState state = saveState();


                        makeTemporaryMove(move);


                        if(!isKinginCheck(WhiteTurn))
                        {

                            legalMoves.push_back(move);

                        }



                        restoreState(state);
                    }

                }


            }

        }

    }



    return legalMoves;


}





void Board ::clearBoard()
{

    for(int i = 0 ; i < 8 ; i++)
    {
        for(int j = 0 ; j < 8 ; j++)
        {
            board[i][j] = ' ' ;
        }
    }
}


void Board::setPiece(int row, int col, char piece)
{

    board[row][col] = piece;


}


char (*Board::getBoard())[8]
{
    return board;
}


void Board::printBoardForAI()
{
    for(int i = 0; i < 8; i++)
    {
        for(int j = 0; j < 8; j++)
        {
            if(board[i][j] == ' ')
                cout << '.';
            else
                cout << board[i][j];
        }

        cout << endl;
    }
}




void Board :: printLegalMovesForAI()
{


    vector<Move> legalMoves = generateLegalMoves(whiteTurn) ;

    for(auto move : legalMoves)
    {
        cout << move.getChessNotation() << endl;
    }


}


bool Board :: getWhiteTurn()
{

    return whiteTurn ;

}





bool Board :: isInsufficientMaterial()
{

    
    int bishop = 0;
    int knight = 0;
    int otherPieces = 0;



    for(int i = 0; i < 8; i++)
    {


        for(int j = 0; j < 8; j++)
        {



            char piece = board[i][j];



            if(piece == 'K' || piece == 'k' || piece == ' ')
            {
                continue;
            }



            if(piece == 'B' || piece == 'b')
            {
                bishop++;
            }


            else if(piece == 'N' || piece == 'n')
            {
                knight++;
            }


            else
            {
                otherPieces++;
            }

        }

    }




    if(otherPieces > 0)
    {
        return false;
    }




    if(bishop + knight <= 1)
    {
        return true;
    }



    return false;
}

bool Board::isFiftyMoveDraw()
{
    return halfmoveClock >= 100;
}

int Board::getHalfmoveClock()
{
    return halfmoveClock;
}

string Board::getPositionKey()
{
    string key;
    key.reserve(80);

    for(int i = 0; i < 8; i++)
    {
        for(int j = 0; j < 8; j++)
        {
            key += (board[i][j] == ' ' ? '.' : board[i][j]);
        }
    }

    key += (whiteTurn ? 'w' : 'b');

    bool stdCols = !chess960
        || (whiteKingHomeCol == 4 && blackKingHomeCol == 4
            && whiteKingsideRookCol == 7 && whiteQueensideRookCol == 0
            && blackKingsideRookCol == 7 && blackQueensideRookCol == 0);
    if(!whiteKingMoved && !whiteKingsideRookMoved && whiteKingsideRookCol >= 0 && board[7][whiteKingHomeCol] == 'K' && board[7][whiteKingsideRookCol] == 'R')
        key += (stdCols ? 'K' : char('A' + whiteKingsideRookCol));
    if(!whiteKingMoved && !whiteQueensideRookMoved && whiteQueensideRookCol >= 0 && board[7][whiteKingHomeCol] == 'K' && board[7][whiteQueensideRookCol] == 'R')
        key += (stdCols ? 'Q' : char('A' + whiteQueensideRookCol));
    if(!blackKingMoved && !blackKingsideRookMoved && blackKingsideRookCol >= 0 && board[0][blackKingHomeCol] == 'k' && board[0][blackKingsideRookCol] == 'r')
        key += (stdCols ? 'k' : char('a' + blackKingsideRookCol));
    if(!blackKingMoved && !blackQueensideRookMoved && blackQueensideRookCol >= 0 && board[0][blackKingHomeCol] == 'k' && board[0][blackQueensideRookCol] == 'r')
        key += (stdCols ? 'q' : char('a' + blackQueensideRookCol));

    key += '|';
    if(lastMoveWasDoublePawn && lastPawnCol >= 0 && lastPawnCol < 8)
    {
        key += char('a' + lastPawnCol);
    }
    else
    {
        key += '-';
    }

    return key;
}

string Board::getFEN()
{
    string fen;
    for(int i = 0; i < 8; i++)
    {
        int empty = 0;
        for(int j = 0; j < 8; j++)
        {
            if(board[i][j] == ' ')
            {
                empty++;
            }
            else
            {
                if(empty > 0)
                {
                    fen += char('0' + empty);
                    empty = 0;
                }
                fen += board[i][j];
            }
        }
        if(empty > 0) fen += char('0' + empty);
        if(i < 7) fen += '/';
    }

    fen += (whiteTurn ? " w " : " b ");

    string castling;
    bool stdCols = !chess960
        || (whiteKingHomeCol == 4 && blackKingHomeCol == 4
            && whiteKingsideRookCol == 7 && whiteQueensideRookCol == 0
            && blackKingsideRookCol == 7 && blackQueensideRookCol == 0);
    if(!whiteKingMoved && !whiteKingsideRookMoved && whiteKingsideRookCol >= 0 && board[7][whiteKingHomeCol] == 'K' && board[7][whiteKingsideRookCol] == 'R')
        castling += (stdCols ? 'K' : char('A' + whiteKingsideRookCol));
    if(!whiteKingMoved && !whiteQueensideRookMoved && whiteQueensideRookCol >= 0 && board[7][whiteKingHomeCol] == 'K' && board[7][whiteQueensideRookCol] == 'R')
        castling += (stdCols ? 'Q' : char('A' + whiteQueensideRookCol));
    if(!blackKingMoved && !blackKingsideRookMoved && blackKingsideRookCol >= 0 && board[0][blackKingHomeCol] == 'k' && board[0][blackKingsideRookCol] == 'r')
        castling += (stdCols ? 'k' : char('a' + blackKingsideRookCol));
    if(!blackKingMoved && !blackQueensideRookMoved && blackQueensideRookCol >= 0 && board[0][blackKingHomeCol] == 'k' && board[0][blackQueensideRookCol] == 'r')
        castling += (stdCols ? 'q' : char('a' + blackQueensideRookCol));
    fen += (castling.empty() ? "-" : castling);

    fen += ' ';
    if(lastMoveWasDoublePawn && lastPawnCol >= 0 && lastPawnCol < 8)
    {
        int epRow = whiteTurn ? 2 : 5;
        fen += char('a' + lastPawnCol);
        fen += char('8' - epRow);
    }
    else
    {
        fen += '-';
    }

    fen += ' ';
    fen += to_string(halfmoveClock);
    fen += ' ';
    fen += to_string(fullmoveNumber);
    return fen;
}

bool Board::loadFEN(const string& fen)
{
    istringstream iss(fen);
    string placement, active, castling, ep;
    int halfmove = 0;
    int fullmove = 1;

    if(!(iss >> placement >> active >> castling >> ep))
    {
        return false;
    }
    if(!(iss >> halfmove))
    {
        halfmove = 0;
    }
    if(halfmove < 0)
    {
        return false;
    }
    if(!(iss >> fullmove))
    {
        fullmove = 1;
    }
    if(fullmove < 1)
    {
        return false;
    }

    char newBoard[8][8];
    for(int i = 0; i < 8; i++)
    {
        for(int j = 0; j < 8; j++)
        {
            newBoard[i][j] = ' ';
        }
    }

    int row = 0, col = 0;
    int whiteKings = 0, blackKings = 0;
    for(char ch : placement)
    {
        if(ch == '/')
        {
            if(col != 8 || row >= 7) return false;
            row++;
            col = 0;
        }
        else if(ch >= '1' && ch <= '8')
        {
            col += (ch - '0');
            if(col > 8) return false;
        }
        else
        {
            string valid = "PNBRQKpnbrqk";
            if(valid.find(ch) == string::npos || col >= 8) return false;
            if(ch == 'K') whiteKings++;
            if(ch == 'k') blackKings++;
            newBoard[row][col] = ch;
            col++;
        }
    }
    if(row != 7 || col != 8 || whiteKings != 1 || blackKings != 1)
    {
        return false;
    }

    if(active != "w" && active != "b")
    {
        return false;
    }
    bool newWhiteTurn = (active == "w");

    int wkHome = -1, bkHome = -1;
    for(int c = 0; c < 8; c++)
    {
        if(newBoard[7][c] == 'K') wkHome = c;
        if(newBoard[0][c] == 'k') bkHome = c;
    }

    bool wK = false, wQ = false, bK = false, bQ = false;
    int wKsCol = -1, wQsCol = -1, bKsCol = -1, bQsCol = -1;
    bool sawShredder = false;
    if(castling != "-")
    {
        for(char ch : castling)
        {
            if(ch == 'K')
            {
                wK = true;
                if(wkHome >= 0)
                {
                    for(int c = 7; c > wkHome; c--)
                    {
                        if(newBoard[7][c] == 'R') { wKsCol = c; break; }
                    }
                }
            }
            else if(ch == 'Q')
            {
                wQ = true;
                if(wkHome >= 0)
                {
                    for(int c = 0; c < wkHome; c++)
                    {
                        if(newBoard[7][c] == 'R') { wQsCol = c; break; }
                    }
                }
            }
            else if(ch == 'k')
            {
                bK = true;
                if(bkHome >= 0)
                {
                    for(int c = 7; c > bkHome; c--)
                    {
                        if(newBoard[0][c] == 'r') { bKsCol = c; break; }
                    }
                }
            }
            else if(ch == 'q')
            {
                bQ = true;
                if(bkHome >= 0)
                {
                    for(int c = 0; c < bkHome; c++)
                    {
                        if(newBoard[0][c] == 'r') { bQsCol = c; break; }
                    }
                }
            }
            else if(ch >= 'A' && ch <= 'H')
            {
                sawShredder = true;
                int fileCol = ch - 'A';
                if(wkHome >= 0 && newBoard[7][fileCol] == 'R')
                {
                    if(fileCol > wkHome) { wK = true; wKsCol = fileCol; }
                    else if(fileCol < wkHome) { wQ = true; wQsCol = fileCol; }
                }
            }
            else if(ch >= 'a' && ch <= 'h')
            {
                sawShredder = true;
                int fileCol = ch - 'a';
                if(bkHome >= 0 && newBoard[0][fileCol] == 'r')
                {
                    if(fileCol > bkHome) { bK = true; bKsCol = fileCol; }
                    else if(fileCol < bkHome) { bQ = true; bQsCol = fileCol; }
                }
            }
            else
            {
                return false;
            }
        }
    }

    int epRow = -1, epCol = -1;
    bool epActive = false;
    if(ep != "-")
    {
        if(ep.length() != 2 || ep[0] < 'a' || ep[0] > 'h' || (ep[1] != '3' && ep[1] != '6'))
        {
            return false;
        }
        epCol = ep[0] - 'a';
        epRow = (ep[1] == '3') ? 4 : 3;
        epActive = true;
    }

    for(int i = 0; i < 8; i++)
    {
        for(int j = 0; j < 8; j++)
        {
            board[i][j] = newBoard[i][j];
        }
    }

    whiteTurn = newWhiteTurn;
    whiteKingHomeCol = (wkHome >= 0) ? wkHome : 4;
    blackKingHomeCol = (bkHome >= 0) ? bkHome : 4;
    whiteKingsideRookCol = (wKsCol >= 0) ? wKsCol : 7;
    whiteQueensideRookCol = (wQsCol >= 0) ? wQsCol : 0;
    blackKingsideRookCol = (bKsCol >= 0) ? bKsCol : 7;
    blackQueensideRookCol = (bQsCol >= 0) ? bQsCol : 0;

    whiteKingMoved = !(wK || wQ) || wkHome < 0;
    blackKingMoved = !(bK || bQ) || bkHome < 0;
    whiteKingsideRookMoved = !wK || wKsCol < 0;
    whiteQueensideRookMoved = !wQ || wQsCol < 0;
    blackKingsideRookMoved = !bK || bKsCol < 0;
    blackQueensideRookMoved = !bQ || bQsCol < 0;

    chess960 = sawShredder
        || ((wK || wQ) && (whiteKingHomeCol != 4 || (wK && whiteKingsideRookCol != 7) || (wQ && whiteQueensideRookCol != 0)))
        || ((bK || bQ) && (blackKingHomeCol != 4 || (bK && blackKingsideRookCol != 7) || (bQ && blackQueensideRookCol != 0)));

    lastPawnRow = epRow;
    lastPawnCol = epCol;
    lastMoveWasDoublePawn = epActive;
    halfmoveClock = halfmove;
    fullmoveNumber = fullmove;

    return true;
}
