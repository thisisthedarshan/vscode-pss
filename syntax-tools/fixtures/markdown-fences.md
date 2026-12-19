# Markdown fences

PSS, C and SystemVerilog fenced blocks in `.md` files use the PSS extension's injection.

```pss
action a_t { rand bit[4] x; }
```

~~~c {.line-numbers}
int main(void) { return 0; }
~~~

```sv
module m; endmodule
```

after
