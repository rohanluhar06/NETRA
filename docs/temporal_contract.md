1. A source dataset record is normalized into one NETRAEvent.

2. NETRAEvent.timestamp represents the source record's primary
   observation/start timestamp as interpreted by its adapter.

3. A NETRAEvent is not itself a detection unit.

4. Short-term detection operates on a 10-second rolling window.

5. Windows are evaluated every 1 second.

6. Multiple NETRAEvents can contribute to the same window.

7. Flow count, packet count, and byte count remain semantically distinct.

8. Rate features are derived from aggregated quantities and the
   defined window duration.

9. Long-term behavioral memory is separate from the short-term window.

10. Temporal parameters are initial design values and must be evaluated experimentally.