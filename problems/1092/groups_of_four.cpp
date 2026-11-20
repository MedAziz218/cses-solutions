#include <iostream>
#include <string>
#include <vector>

using namespace std;

int main() {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    long long n,temp;

    cin >> n;
    if ( (n%2==0 && n%4!=0) || (n%2==1 && (n+1)%4 != 0)  ) {cout<<"NO\n";return 0;}
    cout << "YES\n";
    vector<long long> a;
    vector<long long> b;
    a.reserve(n/2);
    b.reserve(n/2+1);
    for (long long i=n;i>=3;i-=4){
        a.push_back(i);
        if(i-3>0)  a.push_back(i-3);
        b.push_back(i-1);
        b.push_back(i-2);
    }


    cout << a.size() <<"\n";
    temp=0;
    for (auto& x:a){
        cout<<x<<" ";
    }
    cout << "\n";
    cout << b.size() <<"\n";
    temp=0;
    for (auto& x:b){
        cout<<x<<" ";
    }
    cout << "\n";

    return 0;
}