package com.xianyu.admin.repository;

import com.xianyu.admin.entity.Message;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Modifying;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.util.List;

/**
 * 消息数据访问层
 * <p>
 * 提供消息查询、会话聚合、未读统计、批量标记已读等方法。
 * </p>
 *
 * @author xianyu-admin
 * @version 1.0.0
 */
@Repository
public interface MessageRepository extends JpaRepository<Message, Long> {

    /**
     * 根据账号ID查询消息，按接收时间倒序
     *
     * @param accountId 账号ID
     * @return 消息列表
     */
    List<Message> findByAccountIdOrderByReceivedAtDesc(Long accountId);

    /**
     * 查询账号的未读消息
     *
     * @param accountId 账号ID
     * @param read      是否已读
     * @return 未读消息列表
     */
    List<Message> findByAccountIdAndRead(Long accountId, Boolean read);

    /**
     * 统计账号未读消息数量
     *
     * @param accountId 账号ID
     * @param read      是否已读（false）
     * @return 未读数量
     */
    long countByAccountIdAndRead(Long accountId, Boolean read);

    /**
     * 查询账号与某个发送者之间的聊天记录（按时间正序）
     *
     * @param accountId 账号ID
     * @param senderId  发送者ID
     * @return 聊天消息列表
     */
    List<Message> findByAccountIdAndSenderIdOrderByReceivedAtAsc(Long accountId, String senderId);

    /**
     * 统计账号与某个发送者之间的未读消息数
     *
     * @param accountId 账号ID
     * @param senderId  发送者ID
     * @param read      是否已读（false）
     * @return 未读数量
     */
    long countByAccountIdAndSenderIdAndRead(Long accountId, String senderId, Boolean read);

    /**
     * 将指定账号的所有未读消息标记为已读
     *
     * @param accountId 账号ID
     */
    @Modifying
    @Query("UPDATE Message m SET m.read = true WHERE m.accountId = :accountId AND m.read = false")
    void markAllAsReadByAccountId(@Param("accountId") Long accountId);

    /**
     * 将指定账号与某个发送者之间的未读消息标记为已读
     *
     * @param accountId 账号ID
     * @param senderId  发送者ID
     */
    @Modifying
    @Query("UPDATE Message m SET m.read = true WHERE m.accountId = :accountId AND m.senderId = :senderId AND m.read = false")
    void markReadByAccountIdAndSenderId(@Param("accountId") Long accountId, @Param("senderId") String senderId);

    /**
     * 查询所有账号的全部未读消息（消息中心用）
     *
     * @param read 是否已读（false）
     * @return 未读消息列表
     */
    List<Message> findByReadOrderByReceivedAtDesc(Boolean read);

    /**
     * 根据平台消息ID检查是否存在（去重用）
     *
     * @param msgId 平台消息ID
     * @return true 如果已存在
     */
    boolean existsByMsgId(String msgId);

    /**
     * 删除 senderName 以指定前缀开头的消息
     */
    @Modifying
    @Query("DELETE FROM Message m WHERE m.senderName LIKE :prefix")
    void deleteBySenderNamePrefix(@Param("prefix") String prefix);

    /**
     * 删除指定 senderId 的消息
     */
    @Modifying
    @Query("DELETE FROM Message m WHERE m.senderId = :senderId")
    void deleteBySenderId(@Param("senderId") String senderId);

    /**
     * 删除指定 accountId 的全部消息
     */
    @Modifying
    @Query("DELETE FROM Message m WHERE m.accountId = :accountId")
    void deleteByAccountId(@Param("accountId") Long accountId);

    /**
     * 查询所有 senderId 列表
     */
    @Query("SELECT DISTINCT m.senderId FROM Message m WHERE m.accountId = :accountId ORDER BY m.senderId")
    List<String> findDistinctSenderIdsByAccountId(@Param("accountId") Long accountId);

}
