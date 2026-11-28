# OKX public historical data ingestion v1

Status: read-only ingestion primitives and deterministic validation tests. This is not a liquidation model and does not authorize strategy research or trading.

## Safety boundary
- Uses only unauthenticated public GET endpoints listed below.
- No API keys, private account endpoints, order placement/cancellation, WebSocket trading, Telegram, or production workflow imports.
- The module never chooses a strategy, computes a liquidation price, or runs a backtest.
- Do not infer historical margin tiers from today's public tier snapshot.

## Public endpoints verified against the OKX API guide
| Dataset | Endpoint | Purpose | Important limit / caveat |
|---|---|---|---|
| Mark-price candles | `GET /api/v5/market/history-mark-price-candles` | Historical mark OHLC for SWAP instruments | 100 rows/request; 1m–4H and larger bars; backward `after` pagination; recent years are documented but exact retention is not guaranteed |
| Funding history | `GET /api/v5/public/funding-rate-history` | Settled funding events | Only up to 3 months; maximum 400 rows/request; require `realizedRate`, never substitute predicted `fundingRate` |
| Instruments | `GET /api/v5/public/instruments?instType=SWAP` | Contract metadata snapshot | Current open-contract list only; not point-in-time historical metadata |
| Position / margin tiers | **No documented public endpoint in the current OKX API guide** | Not available through this read-only public client | The documented `GET /api/v5/account/position-tiers` is private and specifically describes cross-position limitation under Portfolio Margin; it is not a public historical maintenance-tier archive |

The public data endpoints do not require authentication. Rate limits are endpoint-specific and must be respected; the documented limits are 20 requests/2s for mark-price history and instruments, 10 requests/2s for funding history and position tiers. This implementation deliberately makes no concurrent burst requests.

## Data handling rules
1. Keep the original API response page(s) verbatim in an immutable snapshot directory.
2. Store a manifest with schema version, endpoint, exact query parameters, retrieval UTC timestamp, record count, and SHA-256 of canonical raw response JSON.
3. Reject non-zero API codes, malformed JSON/envelopes, wrong instrument IDs, duplicate/conflicting timestamps, malformed OHLC, missing contract fields, and missing realized funding rates.
4. Only confirmed mark candles (`confirm=1`) are eligible. Incomplete candles are ignored, never silently treated as closed.
5. Sort validated records by timestamp ascending. Run expected-interval gap checks separately; missing intervals are not forward-filled.
6. Historical funding older than the API's three-month window is unavailable from this endpoint. Do not extrapolate or substitute.
7. Current instrument metadata must be snapshotted. Listing/delisting, contract multiplier/value, settlement currency, tick/lot sizes and instrument rule changes must be considered point-in-time inputs.
8. Position-tier responses are tagged `CURRENT_SNAPSHOT_ONLY_NOT_HISTORICAL`. Without archived snapshots from the relevant dates and the effective account tier schedule, liquidation testing must fail closed.
9. Reaching the configured page cap is an error, not a successful partial download.

## Current module
- `research/okx_public_data_v1.py`: endpoint allow-list, unauthenticated GET client, bounded backward pagination, validators, gap detection, manifest hashing, immutable snapshot writer.
- `tests/test_okx_public_data_v1.py`: deterministic mocked-response tests; no live API requests are made by CI.

## Not yet implemented
- No public historical maintenance-tier endpoint or automatic historical tier reconstruction.
- No private account-specific tier/fee/margin-mode inputs (intentionally excluded).
- No mark-price-to-liquidation event engine or partial liquidation simulation.
- No automatic historical contract-metadata archive before the current date.
- No claim that all requested historical periods are available from OKX.
- No data download is performed during CI.

## Acceptance boundary
A successful test run proves only that these ingestion primitives pass their deterministic fixtures. It does not certify source completeness, point-in-time tier availability, exchange-accurate liquidation accounting, profitability, or permission to paper trade.
