#include <iostream>
using namespace std;
constexpr long long unsigned int  mod = 1000000000+7;
long long unsigned int pow2(long long unsigned int n){
    unsigned long long res = 1;
    unsigned long long base = 2;
    
    // simple multiply by 2
    // while (n--){
    //     res = (res<<1) % mod;
    // }
    // return res;
    while (n > 0) {
        if (n & 1) {
            res = (res * base) % mod;
        }
        base = (base * base) % mod;
        n >>= 1;
    }
    return res;
}
int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    long long unsigned int  n;
    cin >> n;
    long long unsigned int res = pow2(n) ;
    cout << res<<'\n';
   


    return 0;
}
