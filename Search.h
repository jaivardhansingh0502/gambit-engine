#ifndef SEARCH_H
#define SEARCH_H

#include "Board.h"
#include <string>
#include <vector>

struct SearchResult
{
    std::string bestMove;
    int score;
    long long nodes;
};

class Search
{
public:
    Search();
    SearchResult findBestMove(Board& board, int maxDepth, int timeLimitMs, bool useBook = true);
    std::vector<SearchResult> findMultiPV(Board& board, int count, int maxDepth, int timeLimitMs);
    unsigned long long perft(Board& board, int depth);
};

#endif
