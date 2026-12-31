# syntax=docker.io/docker/dockerfile:1.20.0@sha256:26147acbda4f14c5add9946e2fd2ed543fc402884fd75146bd342a7f6271dc1d
FROM docker.io/library/golang:1.25.5-alpine@sha256:ac09a5f469f307e5da71e766b0bd59c9c49ea460a528cc3e6686513d64a6f1fb AS builder
WORKDIR /work
COPY go.mod .
COPY src ./src
ARG REVISION
RUN echo "$REVISION" | grep -Eq '^[a-f0-9]{40}$' && \
    CGO_ENABLED=0 go test -ldflags "-X main.revision=$REVISION" ./... && \
    CGO_ENABLED=0 go build -trimpath -ldflags "-X main.revision=$REVISION" -o /demo ./src
FROM scratch
COPY --from=builder /demo /demo
USER 65532:65532
EXPOSE 8080
ENTRYPOINT ["/demo"]
