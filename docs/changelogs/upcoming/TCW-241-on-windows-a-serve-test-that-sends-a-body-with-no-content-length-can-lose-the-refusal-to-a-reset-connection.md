## Internal

- `test_a_write_with_no_content_length_is_refused_and_writes_nothing` sends
  no body. A body sent after the headers could reach `tcw serve` after it
  had refused the write and closed, and Windows then reset the connection,
  so the test failed now and then under load. It still proves the refusal
  does not wait for a body: a server that waited would time out (TCW-241).
