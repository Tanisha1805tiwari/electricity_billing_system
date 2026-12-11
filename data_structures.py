"""Day 2 - Core data structure: a hash table with separate chaining.

Used as an in-memory index: phone number -> customer_id, so the counter
clerk can find a customer by phone in O(1) average time without a DB scan.

    put / get / remove : O(1) average, O(n) worst case (all keys in one bucket)
    resize             : O(n), but amortised O(1) per insert
"""


class _Node:
    __slots__ = ("key", "value", "next")

    def __init__(self, key, value, nxt=None):
        self.key = key
        self.value = value
        self.next = nxt


class HashTable:
    LOAD_FACTOR = 0.75

    def __init__(self, capacity=8):
        self._buckets = [None] * capacity
        self._size = 0

    def _index(self, key):
        return hash(key) % len(self._buckets)

    def put(self, key, value):
        i = self._index(key)
        node = self._buckets[i]
        while node:                      # key exists -> update
            if node.key == key:
                node.value = value
                return
            node = node.next
        self._buckets[i] = _Node(key, value, self._buckets[i])   # insert at head of chain
        self._size += 1
        if self._size / len(self._buckets) > self.LOAD_FACTOR:
            self._resize()

    def get(self, key, default=None):
        node = self._buckets[self._index(key)]
        while node:
            if node.key == key:
                return node.value
            node = node.next
        return default

    def remove(self, key):
        i = self._index(key)
        prev, node = None, self._buckets[i]
        while node:
            if node.key == key:
                if prev:
                    prev.next = node.next
                else:
                    self._buckets[i] = node.next
                self._size -= 1
                return True
            prev, node = node, node.next
        return False

    def _resize(self):
        old = self._buckets
        self._buckets = [None] * (len(old) * 2)
        self._size = 0
        for head in old:
            while head:
                self.put(head.key, head.value)
                head = head.next

    def items(self):
        for head in self._buckets:
            while head:
                yield head.key, head.value
                head = head.next

    def __contains__(self, key):
        return self.get(key, _MISSING) is not _MISSING

    def __len__(self):
        return self._size


_MISSING = object()
