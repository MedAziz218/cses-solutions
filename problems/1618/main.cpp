#include <iostream>
#include <cstdint> 

#define LL uint32_t
using namespace std;

int zeros(int n){
    int res=0;
    int base=5;
    while (n/base){
        res += n/base;
        base*=5;
    }
    return res;
}
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    LL n;
    cin >> n;
    cout << zeros(n) << '\n';

    return 0;
}
