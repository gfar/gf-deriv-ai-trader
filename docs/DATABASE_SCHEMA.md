# Database Schema

PostgreSQL via SQLAlchemy 2 ORM. Migrations are managed by Alembic
(`backend/alembic`). All tables carry `created_at` / `updated_at` timestamps.

## ER overview

```
users 1───* deriv_accounts
users 1───1 trading_settings
users 1───* signals 1───* trades
users 1───* trades *───1 deriv_accounts
users 1───* audit_logs
users 1───* setup_outcomes *───1 signals
```

## Tables

### `users`
| column | type | notes |
| --- | --- | --- |
| id | int PK | |
| email | varchar(255) | unique, indexed |
| hashed_password | varchar(255) | bcrypt |
| full_name | varchar(255) | nullable |
| is_active | bool | default true |
| is_superuser | bool | default false |
| totp_secret | varchar(255) | nullable, for 2FA |
| totp_enabled | bool | default false |

### `deriv_accounts`
| column | type | notes |
| --- | --- | --- |
| id | int PK | |
| user_id | FK users.id | indexed |
| loginid | varchar(64) | Deriv login id |
| currency | varchar(16) | |
| is_virtual | bool | demo vs real |
| encrypted_api_token | varchar(1024) | Fernet-encrypted |
| label | varchar(255) | |
| is_active | bool | |

### `trading_settings` (one per user)
| column | type | notes |
| --- | --- | --- |
| user_id | FK users.id | unique |
| execution_mode | enum | SIGNAL_ONLY / SEMI_AUTO / FULLY_AUTO |
| risk_mode | enum | CONSERVATIVE / MODERATE / AGGRESSIVE |
| risk_percent_override | float | nullable |
| max_daily_loss_percent | float | default 5 |
| max_consecutive_losses | int | default 3 |
| min_confidence | float | default 70 |
| trailing_stop_enabled | bool | |
| break_even_enabled | bool | |
| partial_close_enabled | bool | |
| notify_telegram / notify_email | bool | |

### `signals`
| column | type | notes |
| --- | --- | --- |
| id | int PK | |
| user_id | FK users.id | nullable |
| symbol | varchar(64) | indexed |
| direction | enum | BUY / SELL |
| bias | enum | BULLISH / BEARISH / NEUTRAL |
| confidence | float | 0–100 |
| risk_rating | enum | LOW / MEDIUM / HIGH |
| entry_price / stop_loss / take_profit | float | nullable |
| suggested_lot_size | float | nullable |
| reasons | text | JSON array |
| timeframe_breakdown | text | JSON |
| status | enum | GENERATED…EXECUTED/REJECTED/EXPIRED |

### `trades`
| column | type | notes |
| --- | --- | --- |
| id | int PK | |
| user_id | FK users.id | |
| account_id | FK deriv_accounts.id | nullable |
| signal_id | FK signals.id | nullable |
| symbol | varchar(64) | |
| direction | enum | BUY / SELL |
| status | enum | PENDING/OPEN/CLOSED/CANCELLED/ERROR |
| contract_id / buy_transaction_id | varchar(64) | Deriv refs |
| lot_size / stake | float | |
| entry_price / exit_price / stop_loss / take_profit | float | |
| profit_loss | float | |
| is_paper | bool | paper vs live |

### `audit_logs`
| column | type | notes |
| --- | --- | --- |
| id | int PK | |
| user_id | FK users.id | nullable |
| action | varchar(128) | e.g. `trade.execute` |
| resource | varchar(128) | |
| ip_address | varchar(64) | |
| detail | text | JSON |

### `setup_outcomes` (AI learning)
| column | type | notes |
| --- | --- | --- |
| id | int PK | |
| user_id | FK users.id | nullable |
| signal_id | FK signals.id | nullable |
| symbol | varchar(64) | |
| setup_key | varchar(256) | confluence fingerprint, indexed |
| confidence | float | |
| result | int | +1 win / -1 loss / 0 BE |
| profit_loss | float | |

## Migrations

```bash
cd backend
alembic upgrade head                      # apply
alembic revision --autogenerate -m "msg"  # create new
```
