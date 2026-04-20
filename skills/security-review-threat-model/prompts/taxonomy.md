# Taxonomy — single source of truth

Every enum referenced by `entry-points.md`, `data-flow.md`, and
`synthesis.md` is defined here. If you are redefining a value, do it here
and nowhere else. Prompts reference this file; they do not re-list.

## `entry_points[].kind`

Nine values. Trigger = what tells you the kind is present.

| kind               | detection trigger                                                                                  |
|--------------------|----------------------------------------------------------------------------------------------------|
| `http_route`       | framework route registration: Express `app.get/.post`, FastAPI `@router.`, Flask `@app.route`, Gin `r.GET`, chi `r.Get`, Echo `e.GET`. |
| `graphql_resolver` | `Query`/`Mutation` resolver maps, Apollo `resolvers = {}`, `schema.graphql` + a resolver module, `strawberry.type`, `graphene`. |
| `grpc_method`      | `*_grpc.pb.go`, generated `*_pb2_grpc.py`, `.proto` files plus a server registration (`RegisterXServer`, `add_XServicer_to_server`). |
| `webhook_handler`  | HTTP route whose body is verified via HMAC / signature header / vendor JWT (Stripe `Stripe-Signature`, GitHub `X-Hub-Signature-256`, Slack `X-Slack-Signature`). |
| `queue_consumer`   | SQS `receiveMessage`, Kafka `consumer.subscribe`, RabbitMQ `basic_consume`, PubSub `subscribe`, BullMQ `new Worker(`, Celery `@task`. |
| `cli_command`      | `bin/*`, `cmd/*/main.go`, `click.command`, `argparse.ArgumentParser`, `commander`, `cobra.Command`, `yargs`. |
| `cron_job`         | `cron/*`, `scheduler/*`, `node-cron`, `@schedule`, `schedule.every`, `k8s CronJob`, `APScheduler`. |
| `file_drop`        | code that polls object storage or filesystem as input channel: S3 list+get loops, `watchdog.Observer`, `fs.watch` treated as work intake. |
| `signal_handler`   | `signal.signal(SIGUSR1, …)`, `process.on('SIGUSR2', …)`, Go `signal.Notify` that triggers privileged operations. |

## `entry_points[].auth`

Six values. Discriminator = the one rule that picks this value.

| auth        | discriminator                                                                                       |
|-------------|-----------------------------------------------------------------------------------------------------|
| `none`      | No middleware/decorator/guard checks identity. Handler is reachable unauthenticated.                |
| `session`   | Cookie-based session middleware (`express-session`, Django session, Flask-Login, Rails cookie auth).|
| `bearer`    | JWT/OAuth2 bearer validation — including OAuth2-scope decorators (`@requires_oauth2_scope`), `verify_jwt`, `passport-jwt`, OIDC middleware. |
| `signature` | HMAC or vendor-signature verification of the request body (webhook pattern).                        |
| `internal`  | Reachable only from internal network / peer service (mTLS, internal-only ingress, private VPC).     |
| `unknown`   | Middleware chain is opaque from the handler's neighborhood — do not guess.                          |

## `sensitive_data.category`

Seven values, closed set. Include `none` only when a reviewer might otherwise
expect the field to be sensitive.

| category        | definition                                                                                 |
|-----------------|--------------------------------------------------------------------------------------------|
| `credential`    | Authenticates a principal. Password (plaintext OR hashed), API key, SSH key, encryption key. Hashed passwords stay `credential`, never `pii`. |
| `auth_material` | Short-lived proof of auth. Session id, refresh token, TOTP secret, OAuth refresh token.    |
| `pii`           | Identifies a natural person. Email, legal name, IP address, phone, DOB, address.           |
| `payment`       | PAN, last4, Stripe/Braintree customer id, bank account, routing number.                    |
| `health`        | PHI under HIPAA-class models.                                                              |
| `audit`         | Audit/event log payloads that transitively carry PII or privileged actions.                |
| `none`          | Explicitly not sensitive. Use sparingly — only to pre-empt a reviewer assuming otherwise.  |

## `external_dependencies.kind`

Seven values. Trigger patterns per language where they differ.

| kind             | Node trigger                               | Python trigger                                 | Go trigger                               |
|------------------|--------------------------------------------|------------------------------------------------|------------------------------------------|
| `database`       | `prisma`, `typeorm`, `knex`, `pg`, `mysql2`, `mongodb` | `sqlalchemy`, `psycopg`, `pymongo`, `django.db` | `database/sql`, `gorm`, `pgx`, `sqlc`    |
| `http_api`       | `fetch(`, `axios.`, `got.`, `node-fetch`   | `requests.`, `httpx.`, `urllib.request`        | `http.Get`, `http.Client.Do`, `resty`    |
| `message_queue`  | `amqplib`, `kafkajs`, `@aws-sdk/client-sqs`, `bullmq` | `pika`, `kafka-python`, `boto3.client("sqs")`, `celery` | `segmentio/kafka-go`, `aws-sdk-go sqs`, `nsqio` |
| `object_storage` | `@aws-sdk/client-s3`, `@google-cloud/storage` | `boto3.client("s3")`, `google.cloud.storage`   | `aws-sdk-go s3`, `minio-go`              |
| `dns`            | `dns.resolve`, `dns.lookup`                | `dns.resolver`, `socket.gethostbyname`         | `net.Resolver`, `net.LookupHost`         |
| `smtp`           | `nodemailer`, direct `smtp` client         | `smtplib`, `aiosmtplib`                        | `net/smtp`, `gomail`                     |
| `other`          | anything outbound that fits none above (LDAP, Redis pub/sub, gRPC client, etc.). |         |                                          |

## `external_dependencies.destination`

Tri-state. Discriminator = where the destination URL/host comes from.

| destination          | discriminator                                                                        |
|----------------------|--------------------------------------------------------------------------------------|
| `fixed`              | Hard-coded string literal, constant, or env var set at deploy time. `stripe.com`, internal postgres host. |
| `partner_configured` | Stored per-tenant / per-operator, not end-user editable. Outbound webhook URL in tenant settings. |
| `user_controlled`    | Derived from a request parameter, request body, or user-editable DB column. SSRF surface — flag even behind auth. |
