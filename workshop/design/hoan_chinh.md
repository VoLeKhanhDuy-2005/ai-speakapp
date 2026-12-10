Mở tab Table của DynamoDB Console thuộc Region Tokyo (https://085992663711-ux44mmc5.ap-northeast-1.console.aws.amazon.com/dynamodbv2/home?region=ap-northeast-1#tables)

Nhấn  Create table

| Table name | Partition key (String) | Sort key (String) | Sử dụng |
|---|---|---|---|
| `Topics` | `topicId` | **Không điền** | Chủ đề luyện nói |
| `VoiceSessions` | `pk` | `sk` | Session + lock + quota + config + slot |
| `Transcripts` | `userId` | `sessionId` | Nội dung đối thoại và trạng thái phân tích |
| `Mistakes` | `userId` | `mistakeId` | Kết quả AI phân tích lỗi |