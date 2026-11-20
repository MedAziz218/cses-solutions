#include <iostream>
#include <string>
#include <vector>

using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    // Single integer (long long for potentially large values):
    long long n,temp;

    cin >> n;
    if ( (n%2==0 && n%4!=0) || (n%2==1 && (n+1)%4 != 0)  ) {cout<<"NO\n";return 0;}
    cout<<"YES\n";
    vector<long long> a;
    vector<long long> b;
    if (n==3){
        cout<<"1\n3\n2\n1 2\n"; return 0;
    }
    if (n%4==0){
        for (long long i=1;i<=n/2;i+=2){
            a.push_back(i);
            a.push_back(n-i+1);
            b.push_back(i+1);
            b.push_back(n-(i+1)+1);
        }
    }
    if ((n+1)%4==0){
        long long i=n;
        long long sum=n*(n+1)/4;
        while (sum>=i){
            a.push_back(i);
            sum -= i;
            i--;
        }
        a.push_back(sum);
        for (int k=1;k<=i;k++){
            if (k != sum){
                b.push_back(k);
            }
        }
    }


    cout << a.size() <<"\n";
    for (auto& x:a){
        cout<<x<<" ";
    }
    cout << b.size() <<"\n";
    for (auto& x:b){
        cout<<x<<" ";
    }
    return 0;
}
