# Future Improvements

## Data Resolution & Timing Optimization

### 1. Increase polling resolution to 60 seconds
Currently defaults to 60s but could be more responsive. Need to:
- Test if SWPC updates data every minute consistently
- Verify no rate limiting on their endpoints
- Consider impact on SWPC infrastructure

### 2. Poll-on-scrape vs fixed interval polling
**Current behavior**: Fixed interval polling (fetches every N seconds regardless of Prometheus scrapes)

**Investigate**:
- Switch to on-scrape polling (only fetch when Prometheus scrapes)
- Pros: More efficient, aligns with Prometheus scrape intervals
- Cons: Data might be stale if scrape interval is long
- Implementation: Use custom collector instead of global Gauge metrics

### 3. Optimal polling timing - sync to SWPC publication schedule
**Goal**: Poll immediately after SWPC publishes new data (minimize latency)

**Options to investigate**:
- **WebSocket**: Check if SWPC offers WebSocket/streaming APIs
  - Likely not available based on current JSON endpoints
- **Clock synchronization**: Poll at :01 seconds after each minute
  - Observe SWPC update patterns (e.g., do they publish at :00, :15, :30, :45?)
  - Add configurable offset (e.g., `--poll-offset 1` to poll at :01)
  - Use `schedule` library or precise timing with `asyncio`
- **Conditional requests**: Use HTTP If-Modified-Since headers
  - Check if SWPC supports Last-Modified headers
  - Only fetch if data changed
- **Monitor data timestamps**: Track `time_tag` field changes
  - If timestamp hasn't changed, skip processing
  - Alert if data becomes stale

### 4. Additional metrics to consider
- Parse more fields from SWPC data (proton flux, X-ray flux)
- Add derived metrics (aurora likelihood score based on Bz + speed)
- Add SWPC alert/warning status
- Forecast data vs observed data

### 5. Performance optimizations
- Async HTTP requests (use `aiohttp` instead of `urllib`)
- Connection pooling/reuse
- Parallel fetching of mag/plasma/kp endpoints
- Response caching with smarter invalidation

## Implementation Priority
1. Clock sync to SWPC publication schedule (highest impact on latency)
2. Investigate on-scrape vs polling behavior
3. Async HTTP for parallel fetching
4. Additional metrics (if useful for monitoring)
