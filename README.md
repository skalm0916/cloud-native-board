# Cloud Native Board

HTML/CSS/JS + Nginx / Flask + Gunicorn / PostgreSQL / Kubernetes / GitHub Actions / Argo CD.

## 1. 로컬 테스트
`cp .env.example .env` 후 `.env`의 비밀번호를 수정한다.

```sh
docker compose up --build -d
docker compose ps
curl http://localhost:8080/api/health
```
브라우저에서 http://localhost:8080 접속. 등록, 조회, 수정, 삭제를 확인한다. `docker compose down`은 데이터를 보존하지만 `down -v`는 삭제한다.

## 2. GitHub / Docker Hub
Docker Hub에 공개 repository `board-frontend`, `board-backend` 생성. GitHub에 공개 repository `cloud-native-board` 생성. Settings > Secrets and variables > Actions에 `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`(쓰기 권한) 등록. Actions 워크플로의 GITHUB_TOKEN에 contents:write가 허용되어야 하고 main 직접 push가 허용되어야 한다. 비공개 이미지/저장소는 별도 인증이 필요하다.

```sh
git init -b main
git add .
git commit -m 'Initial board project'
git remote add origin https://github.com/YOUR_GITHUB_USER/cloud-native-board.git
git push -u origin main
```
Actions 성공 및 k8s/kustomization.yaml의 이미지 이름/태그 자동 변경 확인. 첫 배포는 이미지 빌드 후 진행. 이후 소스 변경 전 `git pull --rebase` 실행. CI는 소스/워크플로 변경 push에 반응하며 매니페스트만 변경할 때는 Argo CD가 직접 처리한다.

## 3. Kubernetes 준비
```sh
kubectl get nodes -L kubernetes.io/arch
kubectl get storageclass
kubectl get ingressclass
kubectl get svc -A
kubectl create namespace board
kubectl -n board create secret generic board-db --from-literal=POSTGRES_DB=board --from-literal=POSTGRES_USER=board --from-literal=POSTGRES_PASSWORD='REPLACE_WITH_STRONG_PASSWORD'
```
기본 StorageClass가 없다면 k8s/postgres.yaml의 volumeClaimTemplates[].spec에 `storageClassName: 실제-스토리지클래스` 추가 후 push. 기존 NFS 동적 프로비저너가 있다면 해당 클래스를 사용한다. 정적 NFS만 구성했다면 data-postgres-0 PVC에 바인딩되는 2Gi 이상 PV를 별도 준비해야 한다. NFS는 DB 디렉터리 권한(이미지의 postgres UID/GID), 파일 잠금 및 안정적인 동기 쓰기 지원을 확인한다. 운영 환경에는 검증된 블록 스토리지 권장.

## 4. Argo CD
argocd/application.yaml의 repoURL 수정, namespace가 실제 Argo CD 설치 위치(myargocd)인지 확인. IngressClass도 실제 클러스터와 맞춘다.
```sh
kubectl apply -f argocd/application.yaml
kubectl -n board get pods,svc,ingress,pvc
kubectl -n myargocd get application cloud-native-board
```
Argo CD UI에서 Synced / Healthy 확인. 기존 ingress-nginx 외부 IP를 확인하고 클라이언트 hosts 파일에 `실제_IP board.local` 추가. 브라우저에서 http://board.local 접속. 또는 `curl -H 'Host: board.local' http://실제_IP/api/health`.
