# IAM Role Lab

### Setup

Run ministack using the `AUTH=true` environment variable to let IAM use authentication when resolving the requests:

```sh
docker run -p 4566:4566 -e AUTH=true --name ministack -v /var/run/docker.sock:/var/run/docker.sock ministackorg/minist
ack
```

Then setup the infrastructure:

```sh
./setup.sh
```
