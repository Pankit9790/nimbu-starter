# 🍋 Nimbu

Nimbu is a practice grocery app that promises delivery in 20 minutes. You will build it in class, one part at a time.

A customer can log in, order milk and bread, and complain if something is missing. A small support agent reads the complaint, and our own rules decide if the customer gets a refund.

Everything is made up: the shop, the people and the money.

**What you will use:** Python, Flask, MySQL, SQLAlchemy, JWT login, Docker, pytest, LangChain, Nginx and Streamlit.

## The big picture

![The parts of Nimbu: people, nginx, screens, API, database and language model](docs/architecture.png)

And this is how a request, an order and a complaint travel through the app:

![Three journeys: see products, place an order, send a complaint](docs/journeys.png)

## Start the app

### 1. Install these once

- [Docker Desktop](https://www.docker.com/products/docker-desktop/). Open it and wait until it says that it is running.
- [Git](https://git-scm.com/downloads)
- [VS Code](https://code.visualstudio.com/), or any editor you like
- [Postman](https://www.postman.com/downloads/), the desktop app

### 2. Get the code

1. **One person in the team** clicks **Fork** at the top of this page. This makes the team's own copy.
2. That person opens **Settings > Collaborators** in the copy and adds the teammates.
3. **Everyone** opens the team's copy, clicks the green **Code** button and copies the address. Then run this in a terminal, with your team's address:

```bash
git clone https://github.com/YOUR-TEAM/nimbu-starter.git
cd nimbu-starter
```

### 3. Make your settings file

The app reads its passwords from a file called `.env`. Make it by copying the example.

Windows (PowerShell):

```powershell
Copy-Item .env.example .env
```

Mac or Linux:

```bash
cp .env.example .env
```

### 4. Start it

```bash
docker compose up --build
```

The first time takes a few minutes, because Docker downloads MySQL and Python. Leave this terminal open. The app is ready when you see `Running on http://127.0.0.1:8000`.

### 5. Check it

Open these in your web browser:

- http://localhost:8000/health
- http://localhost:8000/products

Now open a **second terminal** in the same folder and watch the whole story in one run:

```bash
docker compose exec api python demo.py
```

To stop the app, press `Ctrl + C` in the first terminal.

## Sample logins

The password for all of them is `practice123`.

| Email | Role | What they can do |
|---|---|---|
| asha@example.com | customer | order and complain. Order 101 is delivered, order 103 is on its way |
| bilal@example.com | customer | the same, but sees only order 102 |
| store@example.com | store | change products and pack orders |
| rider@example.com | rider | deliver orders |
| support@example.com | support | look after complaints |

## Try it in Postman

**Log in**

1. Make a new request: `POST` `http://localhost:8000/auth/login`
2. Open **Body**, choose **raw** and **JSON**, and paste:

```json
{"email": "asha@example.com", "password": "practice123"}
```

3. Press **Send** and copy the `token` from the answer.

**Place an order**

1. Make a new request: `POST` `http://localhost:8000/orders`
2. Open **Authorization**, choose **Bearer Token** and paste your token.
3. Paste this in the **Body**:

```json
{"items": [{"product_id": 1, "quantity": 2}], "payment_method": "wallet"}
```

**Complain:** the same way, `POST` `http://localhost:8000/tickets`

```json
{"order_id": 101, "message": "Paneer was missing from my bag"}
```

## Class 1: your first tasks

1. **Run it.** Do all the steps above until `/products` shows 15 products.
2. **Read one endpoint.** Open `api/routes/products.py` and find `list_products`. Explain each line to a teammate.
3. **Change something.** In `api/routes/health.py`, add `"app": "Nimbu"` to the answer. Save, and refresh `/health`. You don't need to restart.
4. **Look inside the database.** Run the command below, type the password `practice123`, and then try `SHOW TABLES;` and `SELECT * FROM products;`. Type `exit` to leave.

```bash
docker compose exec db mysql -u nimbu -p nimbu
```

5. **Write your first code.** Add a search, so that `/products?search=milk` works. The steps are in the `TODO class 1` comment in `api/routes/products.py`.
6. **Send it to your team.** Make a branch, save your work and push it. Then open a pull request on GitHub, inside your team's copy.

```bash
git checkout -b product-search
git add api/routes/products.py
git commit -m "Add product search"
git push -u origin product-search
```

**Homework**

- Write `POST /products`, so that store staff can add a product. The steps are in the code.
- Draw the 15 tables on paper and connect them with lines. Read `db/01_tables.sql` for this.
- Add five complaint messages of your own to `api/evals/complaints.csv`, with the issue type you expect.

## What is ready, and what you will write

Every part you will write has a comment that starts with `TODO class ...`. To see them all, search for `TODO` in VS Code. Until you write it, that endpoint answers with status 501 and tells you which class it belongs to.

| Class | Already works | You write |
|---|---|---|
| 1 | database, `GET /health`, `GET /products` | product search, `POST /products` |
| 2 | register, login, roles | pages in the product list, `PATCH /products/<id>`, `PATCH /inventory/<id>` |
| 3 | `POST /orders`, `GET /orders`, `GET /orders/<id>`, `GET /wallet` | `POST /wallet/top-up` |
| 4 | packed and out for delivery, in `PATCH /orders/<id>/status` | cancel, choose a rider, the rider's deliveries, daily report |
| 5 | `POST /tickets`, `GET /tickets/<id>`, the practice model | use a real model, more sample complaints, five tickets a day |
| 6 | first refund rules, logs, `GET /support/queue` | more refund rules, `PATCH /refunds/<id>`, ticket messages, replies written by the model |
| 7 | first version of the screens, Nginx | a basket, approve and reject buttons, putting it online |
| 8 | | fix, test and show your app |

## What is in each folder

```text
nimbu-starter/
  docker-compose.yml      starts all the parts together
  .env.example            names of the settings (your real .env is never committed)
  db/
    01_tables.sql         makes the 15 tables
    02_sample_data.sql    adds made-up products, people and orders
  api/                    the Flask app
    app.py                starts everything. Read this first
    models.py             one Python class for each table
    helpers.py            small functions that many endpoints use
    routes/               the endpoints: read the request, send the answer
    services/
      orders.py           placing an order, step by step
      refunds.py          the refund rules
      agent.py            the support agent, step by step
      llm.py              chooses the model
      fake_llm.py         the practice model
      real_llm.py         a real model, with LangChain
    prompts/              what we tell the model
    evals/                sample complaints, to see how good the model is
    tests/                pytest tests
    demo.py               the whole story in one run
  screens/                Streamlit web pages
  nginx/                  settings of the front door
  docs/                   the pictures above
```

**A good order to read the code:** `app.py`, `routes/products.py`, `routes/auth.py`, `routes/orders.py`, `services/orders.py`, `routes/support.py`, `services/agent.py`, `services/refunds.py`.

## Commands you will use every day

| I want to | Command |
|---|---|
| start the app | `docker compose up --build` |
| run all tests | `docker compose exec api pytest` |
| run the story | `docker compose exec api python demo.py` |
| score the model | `docker compose exec api python -m evals.score_agent` |
| see what went wrong in the API | `docker compose logs api` |
| **delete all data** and start fresh | `docker compose down -v` and then start again |

Two things to know about the sample data:

- MySQL reads the `db` folder only when the database is new. If you change a file there, start fresh.
- Refunds work for 24 hours after delivery. If the agent says "a person will look at this" for the missing paneer, your sample order is too old. Start fresh.

## Use a real model (class 5)

The app starts with a practice model that only looks for words. It needs no key and costs nothing. To use a real one:

1. In `api/requirements.txt`, remove the `# ` in front of `langchain` and in front of one provider.
2. In `.env`, write the model your trainer gives you as `provider:model-name`, and your key. The provider is `openai`, `anthropic` or `google_genai`.

```text
LLM_MODEL=openai:model-name-from-your-trainer
LLM_API_KEY=your-key
```

3. Start again with `docker compose up --build`.

Never put a key in the code or in `.env.example`, and never send one in a chat. If a key reaches GitHub by mistake, delete that key at the provider at once.

## The web pages (class 7)

```bash
docker compose --profile full up --build
```

Open http://localhost:8080 for the shop. The API is then also at http://localhost:8080/api/health.

## Common problems

| What you see | What to do |
|---|---|
| `Cannot connect to the Docker daemon` or `docker daemon is not running` | Open Docker Desktop, wait until it is running, and try again. |
| `Please copy .env.example to .env first` | Do step 3 above. On Windows, check that the file is not called `.env.txt`. |
| `no configuration file provided` | You are in the wrong folder. Run `cd nimbu-starter`. |
| `port is already allocated` | Another program uses the same port. In `docker-compose.yml`, change `8000:8000` to `8001:8000` and open port 8001. |
| `Access denied for user 'nimbu'` | You changed the password in `.env` after the first start. Put it back, or start fresh. |
| `Table ... doesn't exist` | The first start was stopped too early. Start fresh. |
| Status 401 | You are not logged in, or the token is old. Log in again and copy the new token. |
| Status 403 | You are logged in with the wrong role. Look at the sample logins. |
| Status 501 | This part is yours to write. Look for its `TODO`. |
| On Windows, Docker asks for WSL | Run `wsl --install` in PowerShell as administrator, and restart the laptop. |

Still stuck? Copy the **last** lines of the error and show them to a teammate first, and then to your trainer.
