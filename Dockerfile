FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
	PYTHONUNBUFFERED=1 \
	PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
	&& apt-get install -y ffmpeg libavcodec-extra \
	&& rm -rf /var/lib/apt/lists/*

COPY requirements.txt /app/requirements.txt
RUN pip install -r /app/requirements.txt

COPY . /app

# Re-encode all video clips to ensure ffmpeg/MoviePy compatibility
RUN for f in /app/templates/template_one/clips/*.mp4 /app/templates/*.mp4; do \
	if [ -f "$f" ]; then \
		tmpf="${f%.mp4}_reenc.mp4" \
		&& ffmpeg -y -i "$f" -c:v libx264 -profile:v baseline -pix_fmt yuv420p -c:a aac -movflags +faststart "$tmpf" \
		&& mv "$tmpf" "$f"; \
	fi; \
	done

EXPOSE 8001

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
