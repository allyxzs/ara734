.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara734 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara734 demo

grafico:
	./bin/ara734 grafico assets/grafico.svg

serve:
	./bin/ara734 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara734 grafico /tmp/ara734-grafico-check.svg
	diff assets/grafico.svg /tmp/ara734-grafico-check.svg
	./bin/ara734 demo > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
