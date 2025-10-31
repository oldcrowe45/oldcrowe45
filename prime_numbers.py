def generate_primes(limit):
    """
    エラトステネスの篩を使って、limit以下の素数を生成する

    Args:
        limit: 上限値

    Returns:
        素数のリスト
    """
    if limit < 2:
        return []

    # 最初は全ての数を素数候補とする
    is_prime = [True] * (limit + 1)
    is_prime[0] = is_prime[1] = False  # 0と1は素数ではない

    # エラトステネスの篩
    for i in range(2, int(limit**0.5) + 1):
        if is_prime[i]:
            # iの倍数を全て素数ではないとマークする
            for j in range(i*i, limit + 1, i):
                is_prime[j] = False

    # 素数のリストを作成
    primes = [num for num in range(2, limit + 1) if is_prime[num]]
    return primes


if __name__ == "__main__":
    # 100までの素数を生成
    primes_up_to_100 = generate_primes(100)

    print(f"100までの素数の個数: {len(primes_up_to_100)}")
    print(f"素数リスト: {primes_up_to_100}")
