FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LC_ALL=C.UTF-8 \
    LANG=C.UTF-8

WORKDIR /app

# 纯标准库任务：构建期与运行期都不装包、不联网。
COPY app/ /app/

# 冒烟：起始工程能跑完一个可见场景（结果有缺陷，但不报错）。
RUN python3 --version \
 && python3 -m renderer.cli render --scene /app/scenes/v1_cube.json --out /tmp/smoke \
 && ls /tmp/smoke \
 && rm -rf /tmp/smoke
