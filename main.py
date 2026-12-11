import uvicorn

if __name__ == "__main__":
    # python main.py 로 실행하면 http://127.0.0.1:8000 에서 서버가 뜹니다.
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
